// Local test worker for crypto/mlkem and CIRCL. Requires Go 1.26 or newer.
package main

import (
	"crypto"
	"crypto/mlkem"
	"crypto/sha256"
	"io"
	"log"
	"os"

	"github.com/cloudflare/circl/kem"
	"github.com/cloudflare/circl/kem/mlkem/mlkem1024"
	"github.com/cloudflare/circl/kem/mlkem/mlkem768"
)

// Both APIs return errors for key generation, key import and decapsulation.
// Stop the worker on any error so a partial exchange cannot count as a match.
func must[T any](v T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return v
}

func generate(s kem.Scheme, stdlib bool) ([]byte, func([]byte) ([]byte, error)) {
	if stdlib {
		var sk crypto.Decapsulator
		if s == mlkem768.Scheme() {
			sk = must(mlkem.GenerateKey768())
		} else {
			sk = must(mlkem.GenerateKey1024())
		}
		return sk.Encapsulator().Bytes(), sk.Decapsulate
	}
	pk, sk, err := s.GenerateKeyPair()
	if err != nil {
		log.Fatal(err)
	}
	return must(pk.MarshalBinary()), func(ct []byte) ([]byte, error) {
		return s.Decapsulate(sk, ct)
	}
}

func encapsulate(s kem.Scheme, stdlib bool, pk []byte) (ciphertext, secret []byte) {
	if stdlib {
		var ek crypto.Encapsulator
		if s == mlkem768.Scheme() {
			ek = must(mlkem.NewEncapsulationKey768(pk))
		} else {
			ek = must(mlkem.NewEncapsulationKey1024(pk))
		}
		ss, ct := ek.Encapsulate() // CIRCL returns the two values in reverse order.
		return ct, ss
	}
	ct, ss, err := s.Encapsulate(must(s.UnmarshalBinaryPublicKey(pk)))
	if err != nil {
		log.Fatal(err)
	}
	return ct, ss
}

func send(data []byte, size int) {
	if len(data) != size || must(os.Stdout.Write(data)) != size {
		log.Fatal("wrong response size")
	}
}

func main() {
	if len(os.Args) != 3 || (os.Args[1] != "go" && os.Args[1] != "circl") {
		log.Fatal("usage: peer go|circl 768|1024")
	}
	stdlib := os.Args[1] == "go"
	s := map[string]kem.Scheme{"768": mlkem768.Scheme(), "1024": mlkem1024.Scheme()}[os.Args[2]]
	if s == nil {
		log.Fatal("unknown parameter set")
	}

	var decap func([]byte) ([]byte, error)
	var op [1]byte
	for {
		if _, err := io.ReadFull(os.Stdin, op[:]); err == io.EOF {
			return
		} else if err != nil {
			log.Fatal(err)
		}
		var ss []byte
		switch op[0] {
		case 'G':
			var pk []byte
			pk, decap = generate(s, stdlib)
			send(pk, s.PublicKeySize())
			continue
		case 'E':
			pk := make([]byte, s.PublicKeySize())
			must(io.ReadFull(os.Stdin, pk))
			var ct []byte
			ct, ss = encapsulate(s, stdlib, pk)
			send(ct, s.CiphertextSize())
		case 'D':
			if decap == nil {
				log.Fatal("missing key")
			}
			ct := make([]byte, s.CiphertextSize())
			must(io.ReadFull(os.Stdin, ct))
			ss = must(decap(ct))
		default:
			log.Fatal("unknown command")
		}
		if len(ss) != mlkem.SharedKeySize {
			log.Fatal("wrong shared key size")
		}
		confirmation := sha256.Sum256(ss)
		clear(ss)
		send(confirmation[:], sha256.Size)
	}
}
