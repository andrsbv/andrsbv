// replay.py builds this reader with each Go standard library and CT's x509.
package main

import (
	"bytes"
	"crypto/x509"
	"encoding/json"
	"encoding/pem"
	"log"
	"os"
)

func read(path string) []byte {
	data, err := os.ReadFile(path)
	if err != nil {
		log.Fatal(err)
	}
	return data
}

func parse(path string) *x509.Certificate {
	block, rest := pem.Decode(read(path))
	if block == nil || block.Type != "CERTIFICATE" || len(bytes.TrimSpace(rest)) != 0 {
		log.Fatal("expected one certificate")
	}
	cert, err := x509.ParseCertificate(block.Bytes)
	if err != nil {
		log.Fatalf("%s: %v", path, err)
	}
	return cert
}

func main() {
	ca, leaf := parse(os.Args[1]), parse(os.Args[2])
	original := read(os.Args[3])
	if !bytes.Equal(leaf.RawSubjectPublicKeyInfo, original) {
		log.Fatal("unexpected subject key bytes")
	}
	// Decoding a key and validating the certificate path are separate operations.
	var keyOK bool
	if leaf.PublicKey != nil {
		der, err := x509.MarshalPKIXPublicKey(leaf.PublicKey)
		if err != nil || !bytes.Equal(der, original) {
			log.Fatal("public key did not round-trip")
		}
		keyOK = true
	}
	roots := x509.NewCertPool()
	roots.AddCert(ca)
	chains, err := leaf.Verify(x509.VerifyOptions{
		Roots: roots, DNSName: "leaf.example.test", KeyUsages: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
	})
	if err == nil && (len(chains) != 1 || len(chains[0]) != 2 || !chains[0][0].Equal(leaf) || !chains[0][1].Equal(ca)) {
		log.Fatal("unexpected path")
	}
	if err := json.NewEncoder(os.Stdout).Encode(map[string]bool{"path": err == nil, "key": keyOK}); err != nil {
		log.Fatal(err)
	}
}
