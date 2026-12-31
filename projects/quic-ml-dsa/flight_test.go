// Measure complete QUIC handshakes on a lossless, simulated link.
// Only configuration, public certificate and signature sizes, and virtual times are recorded.
package flight_test

import (
	"bytes"
	"context"
	"crypto"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/mldsa"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/csv"
	"io"
	"math/big"
	"net"
	"os"
	"strconv"
	"sync/atomic"
	"testing"
	"testing/synctest"
	"time"

	"github.com/quic-go/quic-go"
	"github.com/quic-go/quic-go/testutils/simnet"
)

const (
	host   = "quic.example.test"
	rounds = 5
)

var algorithms = []string{"P-256", "ML-DSA-44", "ML-DSA-65", "ML-DSA-87"}

func check(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

func newKey(t *testing.T, alg string) crypto.Signer {
	t.Helper()
	if alg == "P-256" {
		k, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
		check(t, err)
		return k
	}
	params := map[string]mldsa.Parameters{
		"ML-DSA-44": mldsa.MLDSA44(), "ML-DSA-65": mldsa.MLDSA65(), "ML-DSA-87": mldsa.MLDSA87(),
	}
	k, err := mldsa.GenerateKey(params[alg])
	check(t, err)
	return k
}

// Generate the entire chain for the fixed virtual clock used by synctest.
func issue(t *testing.T, name string, key crypto.Signer, ca *x509.Certificate, signer crypto.Signer, serial int64) *x509.Certificate {
	t.Helper()
	tmpl := &x509.Certificate{
		Subject:               pkix.Name{CommonName: name},
		SerialNumber:          big.NewInt(serial),
		NotBefore:             time.Date(1999, 12, 31, 0, 0, 0, 0, time.UTC),
		NotAfter:              time.Date(2001, 1, 1, 0, 0, 0, 0, time.UTC),
		BasicConstraintsValid: true,
		IsCA:                  name != host,
		KeyUsage:              x509.KeyUsageCertSign,
	}
	if ca == nil {
		ca = tmpl
	}
	if !tmpl.IsCA {
		tmpl.DNSNames = []string{host}
		tmpl.KeyUsage = x509.KeyUsageDigitalSignature
		tmpl.ExtKeyUsage = []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth}
	}
	der, err := x509.CreateCertificate(rand.Reader, tmpl, ca, key.Public(), signer)
	check(t, err)
	cert, err := x509.ParseCertificate(der)
	check(t, err)
	return cert
}

// Delegate to Go's ordinary TLS signing path. Retain only the length of
// the public CertificateVerify signature, separate from the certificate DER.
type signatureMeter struct {
	crypto.Signer
	size  atomic.Int64
	calls atomic.Int64
}

func (m *signatureMeter) SignMessage(r io.Reader, msg []byte, opts crypto.SignerOpts) ([]byte, error) {
	sig, err := crypto.SignMessage(m.Signer, r, msg, opts)
	if err == nil {
		m.size.Store(int64(len(sig)))
		m.calls.Add(1)
	}
	return sig, err
}

func dial(t *testing.T, roots *x509.CertPool, cert tls.Certificate, group tls.CurveID, rtt time.Duration, size uint16) (elapsed time.Duration, signatureSize int64) {
	t.Helper()
	synctest.Test(t, func(t *testing.T) {
		meter := &signatureMeter{Signer: cert.PrivateKey.(crypto.Signer)}
		cert.PrivateKey = meter
		network := &simnet.Simnet{Router: &simnet.PerfectRouter{}}
		defer network.Close()
		link := simnet.NodeBiDiLinkSettings{Latency: rtt / 2}
		c := network.NewEndpoint(&net.UDPAddr{IP: net.IPv4(192, 0, 2, 1), Port: 9001}, link)
		defer c.Close()
		s := network.NewEndpoint(&net.UDPAddr{IP: net.IPv4(192, 0, 2, 2), Port: 9002}, link)
		defer s.Close()
		cfg := &quic.Config{
			Versions: []quic.Version{quic.Version1}, InitialPacketSize: size,
			DisablePathMTUDiscovery: true,
		}
		srv := &tls.Config{
			Certificates: []tls.Certificate{cert}, NextProtos: []string{"study"},
			MinVersion: tls.VersionTLS13, CurvePreferences: []tls.CurveID{group},
		}
		client := &tls.Config{
			RootCAs: roots, ServerName: host, NextProtos: srv.NextProtos,
			MinVersion: tls.VersionTLS13, CurvePreferences: []tls.CurveID{group},
		}
		listener, err := quic.Listen(s, srv, cfg.Clone())
		check(t, err)
		defer listener.Close()
		ctx, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		start := time.Now()
		conn, err := quic.Dial(ctx, c, s.LocalAddr(), client, cfg.Clone())
		check(t, err)
		elapsed = time.Since(start)
		defer conn.CloseWithError(0, "")
		peer, err := listener.Accept(ctx)
		check(t, err)
		defer peer.CloseWithError(0, "")
		state := conn.ConnectionState()
		cs := state.TLS
		if state.Version != quic.Version1 || state.Used0RTT || cs.DidResume || !cs.HandshakeComplete ||
			cs.Version != tls.VersionTLS13 || cs.CurveID != group || cs.NegotiatedProtocol != "study" ||
			len(cs.VerifiedChains) != 1 || len(cs.VerifiedChains[0]) != len(cert.Certificate)+1 {
			t.Fatal("unexpected transport, handshake or chain")
		}
		for i, raw := range cert.Certificate {
			if !bytes.Equal(cs.VerifiedChains[0][i].Raw, raw) {
				t.Fatal("unexpected certificate")
			}
		}
		signatureSize = meter.size.Load()
		if meter.calls.Load() != 1 || signatureSize == 0 {
			t.Fatal("expected one handshake signature")
		}
		if elapsed < rtt {
			t.Fatal("dial took less than the simulated round trip")
		}
	})
	return elapsed, signatureSize
}

func TestFlights(t *testing.T) {
	var csvData bytes.Buffer
	w := csv.NewWriter(&csvData)
	check(t, w.Write([]string{"round", "issuer", "leaf", "chain", "group", "initial_size", "rtt_ms", "der_bytes", "signature_bytes", "dial_us"}))
	for round := 1; round <= rounds; round++ {
		leaves := make(map[string]crypto.Signer)
		for _, alg := range algorithms {
			leaves[alg] = newKey(t, alg)
		}
		for _, issuer := range algorithms {
			rootKey := newKey(t, issuer)
			root := issue(t, "CA-0", rootKey, nil, rootKey, 1)
			pool := x509.NewCertPool()
			pool.AddCert(root)
			midKey := newKey(t, issuer)
			mid := issue(t, "CA-1", midKey, root, rootKey, 2)
			for i, leaf := range algorithms {
				for _, chain := range []string{"direct", "intermediate"} {
					parent, signer := root, rootKey
					if chain == "intermediate" {
						parent, signer = mid, midKey
					}
					end := issue(t, host, leaves[leaf], parent, signer, int64(i+3))
					cert := tls.Certificate{Certificate: [][]byte{end.Raw}, PrivateKey: leaves[leaf], Leaf: end}
					size := len(end.Raw)
					if chain == "intermediate" {
						cert.Certificate = append(cert.Certificate, mid.Raw)
						size += len(mid.Raw)
					}
					for _, group := range []tls.CurveID{tls.X25519, tls.X25519MLKEM768} {
						for _, initial := range []uint16{1200, 1280} {
							for _, latency := range []int{20, 80} {
								elapsed, sig := dial(t, pool, cert, group, time.Duration(latency)*time.Millisecond, initial)
								check(t, w.Write([]string{
									strconv.Itoa(round), issuer, leaf, chain, group.String(),
									strconv.Itoa(int(initial)), strconv.Itoa(latency), strconv.Itoa(size),
									strconv.FormatInt(sig, 10), strconv.FormatInt(elapsed.Microseconds(), 10),
								}))
							}
						}
					}
				}
			}
		}
	}
	w.Flush()
	check(t, w.Error())
	if path := os.Getenv("FLIGHT_CSV"); path != "" {
		check(t, os.WriteFile(path, csvData.Bytes(), 0644))
	}
	t.Logf("%d verified handshakes", rounds*len(algorithms)*len(algorithms)*16)
}
