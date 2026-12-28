// Keep the test server hybrid-capable even when built in GOPATH mode.
//go:debug tlsmlkem=1

// Measure the first TLS connection from two local builds of the AWS clients.
// The listener is bound to IPv4 loopback. No AWS account or session is used.
package main

import (
	"bufio"
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"debug/buildinfo"
	"encoding/csv"
	"encoding/pem"
	"flag"
	"fmt"
	"io"
	"math/big"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
	"time"
)

const trials = 5

var servers = []struct {
	name   string
	groups []tls.CurveID
}{
	{"hybrid-capable", []tls.CurveID{tls.X25519MLKEM768, tls.X25519}},
	{"hybrid+P384", []tls.CurveID{tls.X25519MLKEM768, tls.X25519, tls.CurveP384}},
	{"hybrid+P384-first", []tls.CurveID{tls.X25519MLKEM768, tls.CurveP384, tls.X25519}},
	{"X25519-only", []tls.CurveID{tls.X25519}},
	{"P384-only", []tls.CurveID{tls.CurveP384}},
}

var native = flag.String("native", "", "path to the local OpenSSL or BoringSSL test peer")

func must[T any](v T, err error) T {
	check(err)
	return v
}

func check(err error) {
	if err != nil {
		panic(err)
	}
}

// Only the temporary public certificate is written to disk.
func localCert(dir string) tls.Certificate {
	public, private, err := ed25519.GenerateKey(rand.Reader)
	check(err)
	cert := &x509.Certificate{
		SerialNumber: big.NewInt(1),
		NotBefore:    time.Now().Add(-time.Minute),
		NotAfter:     time.Now().Add(time.Hour),
		IPAddresses:  []net.IP{net.IPv4(127, 0, 0, 1)},
		KeyUsage:     x509.KeyUsageDigitalSignature,
		ExtKeyUsage:  []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
	}
	der := must(x509.CreateCertificate(rand.Reader, cert, cert, public, private))
	block := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der})
	check(os.WriteFile(filepath.Join(dir, "loopback.pem"), block, 0600))
	return tls.Certificate{Certificate: [][]byte{der}, PrivateKey: private}
}

func client(path, addr, dir string) *exec.Cmd {
	var args []string
	if filepath.Base(path) == "ssmcli" {
		args = []string{"start-session", "--instance-id", "i-00000000000000000", "--region", "us-east-1", "--endpoint", "https://" + addr}
	} else {
		response := fmt.Sprintf(`{"SessionId":"local","StreamUrl":"wss://%s/v1/data-channel/local","TokenValue":"local"}`, addr)
		args = []string{response, "us-east-1", "StartSession", "", `{"Target":"i-00000000000000000"}`, "https://" + addr}
	}
	cmd := exec.Command(path, args...)
	cmd.Dir = dir
	// Use an isolated environment with dummy SDK values and no inherited profiles.
	cmd.Env = []string{
		"HOME=" + dir, "SSL_CERT_FILE=" + filepath.Join(dir, "loopback.pem"), "SSL_CERT_DIR=" + dir,
		"AWS_EC2_METADATA_DISABLED=true", "AWS_SSM_PLUGIN_ADDITIONAL_STREAM_HOSTS=127.0.0.1",
		"AWS_ACCESS_KEY_ID=local-only", "AWS_SECRET_ACCESS_KEY=local-only",
	}
	cmd.Stderr = os.Stderr
	return cmd
}

type counter struct {
	net.Conn
	received int
}

func (c *counter) Read(buf []byte) (int, error) {
	n, err := c.Conn.Read(buf)
	c.received += n
	return n, err
}

type measurement struct {
	offered  bool
	selected tls.CurveID
	bytes    int
	retry    bool
}

// Pass the connected loopback socket as fd 3 and the run's ephemeral key
// through stdin. Neither the test key nor the HTTP request is logged.
func nativeServer(conn *net.TCPConn, dir string, cert tls.Certificate, groups []tls.CurveID, deadline time.Time) (measurement, io.Reader) {
	socket := must(conn.File())
	defer socket.Close()
	ctx, cancel := context.WithDeadline(context.Background(), deadline)
	defer cancel()
	var names []string
	for _, group := range groups {
		name := group.String()
		if group == tls.CurveP384 {
			name = "P-384"
		}
		names = append(names, name)
	}
	proc := exec.CommandContext(ctx, *native, filepath.Join(dir, "loopback.pem"), strings.Join(names, ":"))
	proc.ExtraFiles = []*os.File{socket}
	key := must(x509.MarshalPKCS8PrivateKey(cert.PrivateKey))
	proc.Stdin = bytes.NewReader(pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: key}))
	proc.Stderr = os.Stderr
	response := bufio.NewReader(bytes.NewReader(must(proc.Output())))
	var result measurement
	var group string
	var hellos int
	_, err := fmt.Fscanln(response, &group, &result.bytes, &hellos)
	check(err)
	switch group {
	case "X25519", "x25519":
		result.selected = tls.X25519
	case "X25519MLKEM768":
		result.selected = tls.X25519MLKEM768
	case "P-384", "secp384r1":
		result.selected = tls.CurveP384
	default:
		panic("unexpected TLS group " + group)
	}
	result.retry = hellos == 2
	return result, response
}

func measure(path, dir string, cert tls.Certificate, groups []tls.CurveID) measurement {
	listener := must(net.ListenTCP("tcp4", &net.TCPAddr{IP: net.IPv4(127, 0, 0, 1)}))
	defer listener.Close()
	deadline := time.Now().Add(8 * time.Second)
	check(listener.SetDeadline(deadline))
	cmd := client(path, listener.Addr().String(), dir)
	check(cmd.Start())
	// Stop our child after the request, before a session or a retry can begin.
	defer func() { _ = cmd.Process.Kill(); _ = cmd.Wait() }()
	conn := must(listener.AcceptTCP())
	defer conn.Close()
	check(conn.SetDeadline(deadline))
	var reader io.Reader
	var result measurement
	if *native == "" {
		result, reader = goServer(conn, cert, groups)
	} else {
		result, reader = nativeServer(conn, dir, cert, groups, deadline)
	}
	req := must(http.ReadRequest(bufio.NewReader(reader)))
	if filepath.Base(path) == "ssmcli" {
		if req.Method != "POST" || req.Header.Get("X-Amz-Target") != "AmazonSSM.StartSession" {
			panic("expected SDK StartSession")
		}
	} else if req.Method != "GET" || !strings.EqualFold(req.Header.Get("Upgrade"), "websocket") {
		panic("expected WebSocket upgrade")
	}
	return result
}

func goServer(conn *net.TCPConn, cert tls.Certificate, groups []tls.CurveID) (measurement, io.Reader) {
	wire := &counter{Conn: conn}
	var m measurement
	server := tls.Server(wire, &tls.Config{
		Certificates: []tls.Certificate{cert}, MinVersion: tls.VersionTLS13, MaxVersion: tls.VersionTLS13,
		CurvePreferences: groups,
		GetConfigForClient: func(hello *tls.ClientHelloInfo) (*tls.Config, error) {
			// Count bytes consumed at the first ClientHello, including record headers.
			if m.bytes == 0 {
				m.bytes = wire.received
				m.offered = slices.Contains(hello.SupportedCurves, tls.X25519MLKEM768)
			}
			return nil, nil
		},
	})
	check(server.Handshake())
	state := server.ConnectionState()
	m.selected, m.retry = state.CurveID, state.HelloRetryRequest
	return m, server
}

func setting(path string) (string, string) {
	info := must(buildinfo.ReadFile(path))
	for _, s := range info.Settings {
		if s.Key != "DefaultGODEBUG" {
			continue
		}
		for part := range strings.SplitSeq(s.Value, ",") {
			if val, ok := strings.CutPrefix(part, "tlsmlkem="); ok {
				return info.GoVersion, val
			}
		}
	}
	panic("missing embedded tlsmlkem setting in " + path)
}

func main() {
	flag.Parse()
	if flag.NArg() != 2 {
		panic("usage: go run probe.go [-native PEER] BASE_DIR PATCHED_DIR")
	}
	dir := must(os.MkdirTemp("", "ssm-loopback-"))
	defer os.RemoveAll(dir)
	cert := localCert(dir)
	output := csv.NewWriter(os.Stdout)
	check(output.Write([]string{"go", "binary", "build", "tlsmlkem", "server", "offered_hybrid", "selected", "first_flight_bytes", "retry", "trials"}))
	for _, binary := range []string{"sessionmanagerplugin", "ssmcli"} {
		for i, variant := range []string{"base", "patched"} {
			path := must(filepath.Abs(filepath.Join(flag.Arg(i), binary)))
			version, value := setting(path)
			if value != strconv.Itoa(i) {
				panic("unexpected tlsmlkem setting in " + path)
			}
			for _, peer := range servers {
				patched := variant == "patched"
				wantHybrid := patched && slices.Contains(peer.groups, tls.X25519MLKEM768)
				var first measurement
				for sample := 0; sample < trials; sample++ {
					got := measure(path, dir, cert, peer.groups)
					// When both classical groups are available, record the server's choice.
					hybrid := got.selected == tls.X25519MLKEM768
					if (*native == "" && got.offered != patched) || !slices.Contains(peer.groups, got.selected) ||
						hybrid != wantHybrid || (hybrid && got.retry) || got.bytes == 0 {
						panic(fmt.Sprintf("%s %s %s: unexpected result %+v", version, path, peer.name, got))
					}
					if sample > 0 && got != first {
						panic("inconsistent repeated measurements")
					}
					first = got
				}
				offered := ""
				if *native == "" {
					offered = strconv.FormatBool(first.offered)
				}
				check(output.Write([]string{
					version, binary, variant, value, peer.name, offered, first.selected.String(),
					strconv.Itoa(first.bytes), strconv.FormatBool(first.retry), strconv.Itoa(trials),
				}))
			}
		}
	}
	output.Flush()
	check(output.Error())
}
