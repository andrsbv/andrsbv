// Loaded into CFSSL's cmd/multirootca with go test -overlay.
// Each request stays in process. Only certificates and public keys leave the test.
package main

import (
	"bytes"
	"crypto/rand"
	"crypto/x509"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/cloudflare/cfssl/auth"
	"github.com/cloudflare/cfssl/csr"
	"github.com/cloudflare/cfssl/helpers"
	"github.com/cloudflare/cfssl/initca"
	"github.com/cloudflare/cfssl/multiroot/config"
	"github.com/cloudflare/cfssl/signer"
	"github.com/cloudflare/cfssl/whitelist"
)

const dns = "leaf.example.test"

var algorithms = []struct {
	key       csr.KeyRequest
	signature x509.SignatureAlgorithm
}{
	{csr.KeyRequest{A: "ecdsa", S: 256}, x509.ECDSAWithSHA256},
	{csr.KeyRequest{A: "mldsa44"}, x509.MLDSA44},
	{csr.KeyRequest{A: "mldsa65"}, x509.MLDSA65},
	{csr.KeyRequest{A: "mldsa87"}, x509.MLDSA87},
}

func check(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

func authorities(t *testing.T, out string) (config.RootList, auth.Provider) {
	t.Helper()
	dir := t.TempDir()
	secret := make([]byte, 32)
	_, err := rand.Read(secret)
	check(t, err)
	tokenKey := hex.EncodeToString(secret)
	client, err := auth.New(tokenKey, nil)
	check(t, err)
	policy := fmt.Sprintf(`{
        "auth_keys":{"test":{"type":"standard","key":"%s"}},
        "signing":{"default":{"auth_key":"test","expiry":"24h","usages":["signing","server auth"]}}
    }`, tokenKey)
	profile := filepath.Join(dir, "issuer.json")
	check(t, os.WriteFile(profile, []byte(policy), 0600))
	var ini strings.Builder
	for _, a := range algorithms {
		label := a.key.Algo()
		cert, _, key, err := initca.New(&csr.CertificateRequest{CN: "test root " + label, KeyRequest: &a.key})
		check(t, err)
		keyFile := filepath.Join(dir, label+".key")
		certFile := filepath.Join(out, label+".pem")
		check(t, os.WriteFile(keyFile, key, 0600))
		check(t, os.WriteFile(certFile, cert, 0600))
		fmt.Fprintf(&ini, "[%s]\nprivate = file://%s\ncertificate = %s\nconfig = %s\n", label, keyFile, certFile, profile)
	}
	path := filepath.Join(dir, "roots.conf")
	check(t, os.WriteFile(path, []byte(ini.String()), 0600))
	roots, err := config.Parse(path)
	check(t, err)
	signers = make(map[string]signer.Signer)
	whitelists = make(map[string]whitelist.NetACL)
	check(t, loadSigners(roots, signers, whitelists))
	return roots, client
}

func issue(t *testing.T, client auth.Provider, request []byte, label string) []byte {
	t.Helper()
	req, err := json.Marshal(signer.SignRequest{Label: label, Request: string(request)})
	check(t, err)
	mac, err := client.Token(req)
	check(t, err)
	body, err := json.Marshal(auth.AuthenticatedRequest{Request: req, Token: mac})
	check(t, err)
	w := httptest.NewRecorder()
	dispatchRequest(w, httptest.NewRequest(http.MethodPost, "/api/v1/cfssl/authsign", bytes.NewReader(body)))
	var response struct {
		Success bool
		Result  SignatureResponse
	}
	check(t, json.Unmarshal(w.Body.Bytes(), &response))
	if w.Code != http.StatusOK || !response.Success {
		t.Fatalf("authsign for %s returned HTTP %d, success=%v", label, w.Code, response.Success)
	}
	return []byte(response.Result.Certificate)
}

func TestIssuerMatrix(t *testing.T) {
	base := os.Getenv("MATRIX_OUT")
	if base == "" {
		t.Fatal("run via replay.py")
	}
	for round := 1; round <= 5; round++ {
		out := filepath.Join(base, fmt.Sprint(round))
		check(t, os.Mkdir(out, 0700))
		roots, client := authorities(t, out)
		for _, subject := range algorithms {
			// Keep the request (including the subject key) fixed across issuers.
			req, _, err := csr.ParseRequest(&csr.CertificateRequest{CN: dns, Hosts: []string{dns}, KeyRequest: &subject.key})
			check(t, err)
			parsed, err := helpers.ParseCSRPEM(req)
			check(t, err)
			check(t, parsed.CheckSignature())
			check(t, os.WriteFile(filepath.Join(out, subject.key.Algo()+".spki"), parsed.RawSubjectPublicKeyInfo, 0600))
			if parsed.SignatureAlgorithm != subject.signature {
				t.Fatal("unexpected CSR signature algorithm")
			}
			for _, ca := range algorithms {
				label := ca.key.Algo()
				name := label + "-" + subject.key.Algo()
				cert := issue(t, client, req, label)
				leaf, err := helpers.ParseCertificatePEM(cert)
				check(t, err)
				if leaf.SignatureAlgorithm != ca.signature || !bytes.Equal(leaf.RawSubjectPublicKeyInfo, parsed.RawSubjectPublicKeyInfo) {
					t.Fatalf("%s: unexpected issuer algorithm or changed subject key", name)
				}
				if leaf.IsCA || leaf.KeyUsage != x509.KeyUsageDigitalSignature || len(leaf.ExtKeyUsage) != 1 || leaf.ExtKeyUsage[0] != x509.ExtKeyUsageServerAuth {
					t.Fatalf("%s: unexpected leaf usages", name)
				}
				check(t, leaf.CheckSignatureFrom(roots[label].Certificate))
				check(t, os.WriteFile(filepath.Join(out, name+".pem"), cert, 0600))
			}
		}
	}
}
