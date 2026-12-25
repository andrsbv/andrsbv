# TLS accounting and post-quantum interoperability

[Explore the TLS results](https://andrsbv.github.io/andrsbv/#tls) · [Compare object sizes](https://andrsbv.github.io/andrsbv/#interop)

These are two independent local experiments. One tracks what an application records after successful TLS handshakes. The other exchanges valid public keys, signatures and ciphertexts across two libraries.

## TLS handshake accounting

**Question** · Does Zuul record a successful TLS handshake when a client omits an optional certificate?

Both endpoints completed every handshake on both revisions. The original handler missed five events, one per configuration when the client omitted an optional certificate. The [proposed change in Netflix/zuul #2250](https://github.com/Netflix/zuul/pull/2250) preserved the metadata and recorded one event per handshake.

| Client certificate | Successful per revision | Original events | Patched events |
| --- | ---: | ---: | ---: |
| Not requested | 5 | 5 | 5 |
| Optional, absent | 5 | 0 | 5 |
| Optional, sent | 5 | 5 | 5 |
| Required, sent | 5 | 5 | 5 |
| **Total** | **20** | **15** | **20** |

The Java [session API](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/javax/net/ssl/SSLSession.html#getPeerCertificates()) can report an unverified peer by throwing an exception. On the original success path, the handler then exits before it stores the connection details or increments the counter. The patch handles a missing peer certificate only when client authentication is optional. The PR also tests a separate closed-channel path. The matrix above counts successful handshakes only.

### Run the comparison

Use Linux x86-64, a full JDK 21 and Python 3.12. Run from this directory.

```sh
java -version
python3 run_tls.py
```

[The runner](run_tls.py) fetches 29 JARs from Maven Central and two source files from GitHub, about 27 MB in total. It verifies every SHA-256 digest against [the manifest](inputs.sha256) before compilation. To work offline, supply a directory containing those 31 files, each named by its hex digest, with `python3 run_tls.py --offline /path/to/inputs`.

The runner compiles the handler at [1886845](https://github.com/Netflix/zuul/commit/18868457026b6a42074c66d9cfd558530bacaaa9) and [6294e9a](https://github.com/andrsbv/zuul/commit/6294e9a888f6a01f1b6fb1f5977e9bc5e3c29cd8) separately with [the same Java fixture](HandshakeMatrixTest.java). It uses Zuul Core 4.1.9 for surrounding classes, Netty 4.2.18.Final, tcnative 2.0.84.Final and JUnit Platform 1.13.4. This isolates the handler from changes elsewhere in the framework. The runner exits with an error if any row differs from [before.csv](before.csv) or [after.csv](after.csv).

- Each case creates a fresh pair of Netty embedded channels and an empty metrics registry. The TLS engines exchange data in memory using temporary certificates.
- Both JDK and Netty OpenSSL run with TLS 1.2 and 1.3. A fifth configuration restricts both Netty OpenSSL peers to X25519MLKEM768 under TLS 1.3. The `groups` column records configuration. It makes no claim about which group a default configuration selected.
- `connected` requires success at both ends. `metadata` checks the protocol, authentication mode and client certificate against the fixture. `events` sums the registry's `server.ssl.handshake` counters.

The 20 scenarios are a deliberately balanced test matrix. The fraction of missing events does not estimate how often this occurs in production.

## Post-quantum interoperability

**Question** · Can PQCrypto and OpenSSL accept each other's output in both directions?

The 11 cases in [backbone-hq/pqcrypto #26](https://github.com/backbone-hq/pqcrypto/pull/26) cover interoperability and ML-DSA context mismatches. [This separate runner](pq_interop.py) repeats the checks with fresh keys and records sizes for each parameter set. One complete run produced the following [aggregate measurements](interop.csv).

| Parameter set | Public key, B | Signature or ciphertext, B | OpenSSL → PQCrypto | PQCrypto → OpenSSL |
| --- | ---: | ---: | ---: | ---: |
| ML-DSA-44 | 1,312 | 2,420 | 200 | 200 |
| ML-DSA-65 | 1,952 | 3,309 | 200 | 200 |
| ML-DSA-87 | 2,592 | 4,627 | 200 | 200 |
| ML-KEM-768 | 1,184 | 1,088 | 100 | 100 |
| ML-KEM-1024 | 1,568 | 1,568 | 100 | 100 |

For [ML-DSA](https://csrc.nist.gov/pubs/fips/204/final), an arrow runs from signer to verifier. Each set uses four binary messages of 0, 1, 1,024 and 16,384 bytes, with no context or a 16-byte context, and 25 fresh key pairs per condition in each direction. That yields 1,200 signature verifications.

For [ML-KEM](https://csrc.nist.gov/pubs/fips/203/final), the arrow runs from the encapsulating library to the decapsulating library. The recipient generates a key pair and sends its raw public key to the other implementation. The test compares the resulting shared secrets in memory. Two sets, two directions and 100 trials produce 400 comparisons.

### Repeat the trials

```sh
workdir=$(mktemp -d)
python3.12 -m venv "$workdir/env"
. "$workdir/env/bin/activate"
python -m pip install --only-binary=:all: pqcrypto==1.0.0 cryptography==50.0.0
python pq_interop.py > "$workdir/replay.csv"
diff -u interop.csv "$workdir/replay.csv"
```

I ran this twice on Linux x86-64 with Python 3.12.16 and OpenSSL 4.0.1 through cryptography. Both runs gave identical counts and byte lengths. The program prints library versions to stderr and writes the table only after all checks pass. The CSV contains no keys, signatures, ciphertexts or secrets.

The sizes cover raw objects, excluding certificate and protocol framing. These positive checks establish compatibility for the tested cases. They cannot establish security, certify a library or predict application performance.
