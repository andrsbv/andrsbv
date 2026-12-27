// Run only against the public fixtures selected by replay.py.
package main

import (
	"crypto/mldsa"
	"crypto/mlkem"
	"crypto/sha256"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/asn1"
	"fmt"
	"io"
	"os"
	"runtime"
)

func check(err error) {
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func must[T any](value T, err error) T {
	check(err)
	return value
}

func send(data []byte) {
	_, err := os.Stdout.Write(data)
	check(err)
}

// Go uses raw ML-KEM keys. Only unpack the seed and SPKI of the pinned
// examples here. This helper is not a general PKCS#8 parser.
type seedInfo struct {
	Version   int
	Algorithm pkix.AlgorithmIdentifier
	Private   []byte
}
type publicInfo struct {
	Algorithm pkix.AlgorithmIdentifier
	Public    asn1.BitString
}

func unpack(data []byte, target any) {
	if len(must(asn1.Unmarshal(data, target))) != 0 {
		check(fmt.Errorf("trailing data in fixture"))
	}
}

type encapsulator interface {
	Bytes() []byte
	Encapsulate() ([]byte, []byte)
}

func kem(op string, der []byte) {
	var id pkix.AlgorithmIdentifier
	var key []byte
	private := op == "derive" || op == "decap"
	if private {
		var info seedInfo
		unpack(der, &info)
		var value asn1.RawValue
		unpack(info.Private, &value)
		if info.Version != 0 || value.Class != asn1.ClassContextSpecific || value.Tag != 0 || value.IsCompound {
			check(fmt.Errorf("expected seed fixture"))
		}
		id, key = info.Algorithm, value.Bytes
	} else {
		var info publicInfo
		unpack(der, &info)
		if info.Public.BitLength != 8*len(info.Public.Bytes) {
			check(fmt.Errorf("expected complete octets"))
		}
		id, key = info.Algorithm, info.Public.Bytes
	}
	if len(id.Parameters.FullBytes) != 0 {
		check(fmt.Errorf("expected absent parameters"))
	}
	var ek encapsulator
	var decapsulate func([]byte) ([]byte, error)
	switch id.Algorithm.String() {
	case "2.16.840.1.101.3.4.4.2":
		if private {
			dk := must(mlkem.NewDecapsulationKey768(key))
			ek, decapsulate = dk.EncapsulationKey(), dk.Decapsulate
		} else {
			ek = must(mlkem.NewEncapsulationKey768(key))
		}
	case "2.16.840.1.101.3.4.4.3":
		if private {
			dk := must(mlkem.NewDecapsulationKey1024(key))
			ek, decapsulate = dk.EncapsulationKey(), dk.Decapsulate
		} else {
			ek = must(mlkem.NewEncapsulationKey1024(key))
		}
	default:
		check(fmt.Errorf("unexpected ML-KEM algorithm"))
	}
	switch op {
	case "derive", "public":
		raw := ek.Bytes()
		send(must(asn1.Marshal(publicInfo{id, asn1.BitString{Bytes: raw, BitLength: 8 * len(raw)}})))
	case "encap":
		secret, ct := ek.Encapsulate()
		digest := sha256.Sum256(secret)
		clear(secret)
		send(digest[:])
		send(ct)
	case "decap":
		secret := must(decapsulate(must(io.ReadAll(os.Stdin))))
		digest := sha256.Sum256(secret)
		clear(secret)
		send(digest[:])
	default:
		check(fmt.Errorf("unknown KEM operation"))
	}
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "version" {
		fmt.Println(runtime.Version())
		return
	}
	if len(os.Args) < 4 {
		check(fmt.Errorf("usage: bridge op key family [message]"))
	}
	op, der, family := os.Args[1], must(os.ReadFile(os.Args[2])), os.Args[3]
	if family == "mlkem" {
		kem(op, der)
		return
	}
	if family != "mldsa" {
		check(fmt.Errorf("unknown signature algorithm"))
	}
	if (op == "sign" || op == "verify") && len(os.Args) != 5 {
		check(fmt.Errorf("need a message"))
	}
	switch op {
	case "derive", "sign":
		k := must(x509.ParsePKCS8PrivateKey(der)).(*mldsa.PrivateKey)
		if op == "derive" {
			send(must(x509.MarshalPKIXPublicKey(k.Public())))
			return
		}
		send(must(k.Sign(nil, must(os.ReadFile(os.Args[4])), nil)))
	case "public", "verify":
		k := must(x509.ParsePKIXPublicKey(der)).(*mldsa.PublicKey)
		if op == "public" {
			send(must(x509.MarshalPKIXPublicKey(k)))
			return
		}
		check(mldsa.Verify(k, must(os.ReadFile(os.Args[4])), must(io.ReadAll(os.Stdin)), nil))
	default:
		check(fmt.Errorf("unknown signature operation"))
	}
}
