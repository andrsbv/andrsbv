// Keep the test server hybrid-capable even when built in GOPATH mode.
//go:debug tlsmlkem=1

// Measure the first TLS connection from two local builds of the AWS clients.
// The listener is bound to IPv4 loopback. No AWS account or session is used.
package main

import (
	"bufio"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"debug/buildinfo"
	"encoding/csv"
	"encoding/pem"
	"fmt"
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
		SerialNumber: big.NewInt(1), NotBefore: time.Now().Add(-time.Minute), NotAfter: time.Now().Add(time.Hour),
		IPAddresses: []net.IP{net.IPv4(127, 0, 0, 1)},
		KeyUsage:    x509.KeyUsageDigitalSignature,
		ExtKeyUsage: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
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

func measure(path, dir string, cert tls.Certificate, groups []tls.CurveID) measurement {
	listener := must(net.ListenTCP("tcp4", &net.TCPAddr{IP: net.IPv4(127, 0, 0, 1)}))
	defer listener.Close()
	deadline := time.Now().Add(8 * time.Second)
	check(listener.SetDeadline(deadline))
	cmd := client(path, listener.Addr().String(), dir)
	check(cmd.Start())
	// Stop our child after the request, before a session or a retry can begin.
	defer func() { _ = cmd.Process.Kill(); _ = cmd.Wait() }()
	wire := &counter{Conn: must(listener.Accept())}
	defer wire.Close()
	check(wire.SetDeadline(deadline))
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
	req := must(http.ReadRequest(bufio.NewReader(server)))
	if filepath.Base(path) == "ssmcli" {
		if req.Method != "POST" || req.Header.Get("X-Amz-Target") != "AmazonSSM.StartSession" {
			panic("expected SDK StartSession")
		}
	} else if req.Method != "GET" || !strings.EqualFold(req.Header.Get("Upgrade"), "websocket") {
		panic("expected WebSocket upgrade")
	}
	return m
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
	if len(os.Args) != 3 {
		panic("usage: go run probe.go BASE_DIR PATCHED_DIR")
	}
	dir := must(os.MkdirTemp("", "ssm-loopback-"))
	defer os.RemoveAll(dir)
	cert := localCert(dir)
	output := csv.NewWriter(os.Stdout)
	check(output.Write([]string{"go", "binary", "build", "tlsmlkem", "server", "offered_hybrid", "selected", "first_flight_bytes", "retry", "trials"}))
	for _, binary := range []string{"sessionmanagerplugin", "ssmcli"} {
		for i, variant := range []string{"base", "patched"} {
			path := must(filepath.Abs(filepath.Join(os.Args[i+1], binary)))
			version, value := setting(path)
			if value != strconv.Itoa(i) {
				panic("unexpected tlsmlkem setting in " + path)
			}
			for _, peer := range []string{"hybrid-capable", "X25519-only", "P384-only"} {
				groups := []tls.CurveID{tls.X25519}
				want := tls.X25519
				switch peer {
				case "hybrid-capable":
					groups = append(groups, tls.X25519MLKEM768)
					if variant == "patched" {
						want = tls.X25519MLKEM768
					}
				case "P384-only":
					groups = []tls.CurveID{tls.CurveP384}
					want = tls.CurveP384
				}
				var first measurement
				for sample := 0; sample < trials; sample++ {
					got := measure(path, dir, cert, groups)
					// A classical group can require a retry if its share wasn't sent up front.
					if got.offered != (variant == "patched") || got.selected != want || (want == tls.X25519MLKEM768 && got.retry) || got.bytes == 0 {
						panic(fmt.Sprintf("%s %s %s: unexpected result %+v", version, path, peer, got))
					}
					if sample > 0 && got != first {
						panic("inconsistent repeated measurements")
					}
					first = got
				}
				check(output.Write([]string{version, binary, variant, value, peer, strconv.FormatBool(first.offered), first.selected.String(), strconv.Itoa(first.bytes), strconv.FormatBool(first.retry), strconv.Itoa(trials)}))
			}
		}
	}
	output.Flush()
	check(output.Error())
}
