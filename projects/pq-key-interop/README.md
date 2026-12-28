# Post-quantum keys across BoringSSL, OpenSSL, AWS-LC and Go

## Can the same test key survive a PKCS#8 export?

For ML-KEM-768, the original seed-only file is **86 bytes**. OpenSSL 3.5.10 wrote **2,498 bytes** by default. Node.js 24.24.0, also reporting OpenSSL 3.5.10, wrote **86 bytes**. Both outputs yielded exactly the expected public key in OpenSSL. Only the shorter file imported in this build of Google BoringSSL.

I tested four key pairs from the [examples in Swift Crypto PR 511](https://github.com/apple/swift-crypto/pull/511) on Linux. This is an independent check of published fixtures. The experiment does not run Swift or test an Apple service.

| Starting with four seed-only inputs | Output matched | BoringSSL | AWS-LC | OpenSSL |
| --- | --- | ---: | ---: | ---: |
| Original input | Seed only | 4/4 | 4/4 | 4/4 |
| OpenSSL pkey, default provider | Seed and expanded key | 0/4 | 2/4 | 4/4 |
| Node.js KeyObject.export | Seed only | 4/4 | 4/4 | 4/4 |
| OpenSSL pkey, explicit seed-only output | Seed only | 4/4 | 4/4 | 4/4 |

Each fraction counts byte-for-byte public SPKI matches after importing a private file. I classified the private output by comparing the complete DER with the original fixtures. File length alone would be insufficient. The two OpenSSL builds share a version number. Their build configuration and callers may differ.

The [40 recorded paths](roundtrips.csv) also cover the four combined and two expanded-only inputs. Both Node.js and explicit seed-only OpenSSL output preserved the seed from all four combined files. Neither expanded-only input contains a seed. With seed-only output requested, OpenSSL produced no file in either case. The corresponding CSV rows have empty reader results.

[BoringSSL documents seed-only private encodings](https://github.com/google/boringssl/blob/f24cd3cd5e22fcfda0080cfe2da127db5b26e8d3/include/openssl/evp.h#L189-L227). The parser returned `PRIVATE_KEY_WAS_NOT_SEED` for all 18 non-seed outputs in the table, counting the original controls. OpenSSL documents the output formats for [ML-DSA](https://docs.openssl.org/3.5/man7/EVP_PKEY-ML-DSA/) and [ML-KEM](https://docs.openssl.org/3.5/man7/EVP_PKEY-ML-KEM/). Node.js here is a separate export path using OpenSSL. These observations apply only to these versions, fixtures and options.

### Do the re-exported keys work?

The 16 successful re-exports shared by all three readers reduce to four distinct private DER files. Each is identical to one original seed fixture. I used one copy per key in [operations between BoringSSL and three peers](boringssl.csv). The peers were OpenSSL, AWS-LC and Go. Every pair ran in both directions.

- **240/240 signature checks** across ML-DSA-65 and ML-DSA-87, four message lengths and five trials.
- **240/240 shared-secret comparisons** across ML-KEM-768 and ML-KEM-1024, with 20 fresh encapsulations per direction and algorithm.
- AWS-LC also decapsulated the same 20 ML-KEM-768 ciphertexts from BoringSSL using the expanded key. This repeats the operation on existing ciphertexts.

These counts are separate from the earlier three-library run below. All inputs are public examples. The CSVs contain no private material or shared secrets. Never deploy the example keys.

## Earlier three-library comparison

Can a library use a private key even when it cannot export the matching public key? In AWS-LC 5.15.0, the expanded ML-KEM-768 example worked for **40 of 40 decapsulations**. Calling `i2d_PUBKEY` on the imported key returned `OPERATION_NOT_SUPPORTED_FOR_THIS_KEYTYPE`. With the seed for the same key, both operations worked.

I started with [d-date’s proposed Swift Crypto examples](https://github.com/d-date/swift-crypto/blob/20a4241f09ef28919c62507afa1a49b390f8829d/Tests/CryptoExtrasTests/PostQuantumDERVectors.swift). My [comment on apple/swift-crypto #511](https://github.com/apple/swift-crypto/pull/511#issuecomment-8113631360) covers the OpenSSL check. The three-library comparison below is a separate Linux experiment. I did not build Swift or run the proposed Swift implementation.

## Public-key encodings

The file contains four example key pairs across ML-DSA-65, ML-DSA-87, ML-KEM-768 and ML-KEM-1024. For each private input I exported the corresponding public key. For each public input I read and re-encoded it. A match means that every byte of the DER SubjectPublicKeyInfo (SPKI) equals the public example for that algorithm.

| Input | OpenSSL 3.5.10 | AWS-LC 5.15.0 | Go 1.27.5 |
| --- | --- | --- | --- |
| Public key | 4/4 | 4/4 | 4/4 |
| Seed only | 4/4 | 4/4 | 4/4 |
| Seed and expanded key | 4/4 | 2/4 | Untested |
| Expanded key only | 2/2 | 1/2 | Untested |

[All 14 examples and their sizes](formats.csv)

AWS-LC rejected both combined ML-KEM examples during import with `DECODE_ERROR`. The expanded-only ML-KEM-768 example imported successfully. Its export failure is the reason for the follow-up decapsulation test. These observations apply to the AWS-LC source in [awscrt 0.38.3](https://pypi.org/project/awscrt/0.38.3/). Later revisions may behave differently.

The [Go adapter](bridge.go) uses `crypto/x509` for ML-DSA. For ML-KEM it reads the seed or public key from these specific ASN.1 structures and passes the raw bytes to `crypto/mlkem`. The Go column measures that adapter. I only tested the seed and public forms with Go.

## Cross-library operations

Each library sent data to each of the other two. The private input was the seed unless indicated. [Results by direction and message size](exchanges.csv) include all six ordered pairs.

| Check | Trials | Passed |
| --- | --- | --- |
| Sign in one library, verify in another | 2 ML-DSA variants × 6 directions × 4 message sizes × 5 runs | 240/240 |
| Encapsulate in one library, decapsulate in another | 2 ML-KEM variants × 6 directions × 20 runs | 240/240 |
| Repeat ML-KEM-768 decapsulation in AWS-LC with the expanded key | 20 ciphertexts from Go and 20 from OpenSSL, reused from the previous row | 40/40 |

Messages were 0, 1, 64 and 4,096 bytes long. The [driver](replay.py) checks signature and ciphertext lengths and compares SHA-256 digests of the two shared secrets. The CSVs contain counts and encoding results only. The 40 repeat checks reuse ciphertexts, so the experiment generated 240 encapsulations in total.

A clean rebuild produced identical CSVs. The results cover only these public test keys and builds. Never use these example keys in production.

## Reproduce the OpenSSL check

Run from this directory on Linux with Python 3.11+ and OpenSSL 3.5.10. [vectors.py](vectors.py) also works on its own. It verifies the source file’s SHA-256 digest before reading the PEM literals.

```sh
curl -fsSLO https://raw.githubusercontent.com/d-date/swift-crypto/20a4241f09ef28919c62507afa1a49b390f8829d/Tests/CryptoExtrasTests/PostQuantumDERVectors.swift
python3 vectors.py PostQuantumDERVectors.swift
```

The expected output has ten `derived` rows and four `re-encoded` rows, all marked `match`.

## Reproduce the three-library comparison

I used Debian 13 on x86-64, Python 3.12.16, GCC 14.2, Go 1.27.5 and the OpenSSL 3.5.10 headers and shared library. The build also needs Make, CMake, Ninja, Perl, pip and setuptools. The commands below use the file downloaded above and build [the C adapter](bridge.c) twice so each executable links to one library.

```sh
set -eu
work=$(mktemp -d)
python3 -m pip download --no-deps --no-binary=awscrt --no-build-isolation \
  awscrt==0.38.3 -d "$work"
archive="$work/awscrt-0.38.3.tar.gz"
sha=0c9ba8bcd504aec7a7fd1dadd7055e832ef5d9306896954c14ed36814a4a4e91
printf '%s  %s\n' "$sha" "$archive" | sha256sum -c -
tar -xzf "$archive" -C "$work"
export AWSLC_SRC="$work/awscrt-0.38.3/crt/aws-lc"
export AWSLC_BUILD="$work/aws-lc-build"
cmake -S "$AWSLC_SRC" -B "$AWSLC_BUILD" -GNinja \
  -DBUILD_TESTING=OFF -DBUILD_TOOL=OFF -DBUILD_LIBSSL=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$AWSLC_BUILD" --target crypto --parallel 4
make clean
make -j3
python3 replay.py PostQuantumDERVectors.swift --check
```

The program prints all three versions and writes new CSVs under `build/`. The `--check` flag compares them byte for byte with the recorded files. Omit it to collect results for a different version. The driver stops on unexpected process errors, mismatched public keys, failed verifications or unequal shared-secret digests.

## Reproduce the BoringSSL and Node.js comparison

Start with the preceding build and the pinned fixture. Keep `AWSLC_SRC`, `AWSLC_BUILD` and `work` set in the same shell. The additional requirements are Node.js 24.24.0, Git and a C++ toolchain for BoringSSL. Run on Linux from this directory.

```sh
export BSSL_SRC="$work/boringssl"
export BSSL_BUILD="$work/boringssl-build"
git clone https://github.com/google/boringssl.git "$BSSL_SRC"
git -C "$BSSL_SRC" checkout --detach f24cd3cd5e22fcfda0080cfe2da127db5b26e8d3
cmake -S "$BSSL_SRC" -B "$BSSL_BUILD" -GNinja \
  -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build "$BSSL_BUILD" --target crypto --parallel 4
make -j3 roundtrip
python3 -m unittest test_roundtrip -v
python3 roundtrip.py PostQuantumDERVectors.swift --check
```

[roundtrip.py](roundtrip.py) runs the OpenSSL CLI and [Node.js exporter](reencode.cjs) on the same byte strings, then sends each resulting file to the three C readers. The explicit OpenSSL control sets `-provider default -provparam ml-kem.output_formats=seed-only` or the ML-DSA equivalent. The driver recognizes specific diagnostics from these builds and rejects unexpected errors, timeouts, partial exports and unrecognized encodings. A clean rebuild matched all four result CSVs byte for byte.
