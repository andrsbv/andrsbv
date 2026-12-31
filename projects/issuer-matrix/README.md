# Can a reader verify a certificate and still have no public key for its subject?

Yes. With an ECDSA P-256 issuer and an ML-DSA-65 leaf, Go 1.26.6 and Google's Certificate Transparency Go library each verified **5/5 paths** and returned a **nil leaf public key in 5/5**. Swapping the algorithms reversed the outcome. Both readers decoded the ECDSA leaf key, and neither verified the ML-DSA-65 signature path.

The issuer signs the certificate. The subject has its own key, and the two algorithms can differ. A path check alone tells us too little about what the application can do with the subject's key.

## Results

All four readers received the same 80 certificates. Each column counts certificates, and the last column counts the intersection of the first two in the same trials.

| Reader | Path verified | Leaf key reproduced | Both |
| --- | ---: | ---: | ---: |
| Go 1.27.5 | 80 | 80 | 80 |
| OpenSSL 3.5.10 | 80 | 80 | 80 |
| Go 1.26.6 | 20 | 20 | 5 |
| [Google CT Go v1.5.0](https://github.com/google/certificate-transparency-go/tree/a528422f92d835eb430e5ca70f0a4de3357b28f2/x509) | 20 | 20 | 5 |

For the last two readers, the five ECDSA-to-ECDSA certificates passed both checks. Each reader verified the path alone in 15 cases and reproduced the key alone in 15 others. The remaining 45 cases paired two ML-DSA algorithms and passed neither check.

[Swap the issuer and leaf](https://andrsbv.github.io/andrsbv/#certificates) · [All 64 cells](results.csv) · [Issuer setup](issue_test.go) · [Go and CT reader](verify.go) · [Replay and OpenSSL checks](replay.py)

## What changed in CFSSL

[Cloudflare CFSSL #1476](https://github.com/cloudflare/cfssl/issues/1476) asks about ML-DSA roots in `multirootca`. At [e67926c](https://github.com/cloudflare/cfssl/tree/e67926cc38c87f38a7c11a2d77d6d46b72163b3b), the configuration loader can read those keys, but the command rejects them when registering a signer. [The proposed change](https://github.com/andrsbv/cfssl/commit/3707cb7fa97cfe973047c9b9250ae995a04bc586) passes them to the existing local signer and keeps the error for unsupported key types. [CFSSL PR #1492](https://github.com/cloudflare/cfssl/pull/1492) proposes that change. The study pins the exact commit so it can be replayed independently of the review.

## How the comparison works

1. Each of five rounds creates four fresh authorities and four fresh certificate signing requests (CSRs). The algorithms on each side are ECDSA P-256, ML-DSA-44, ML-DSA-65 and ML-DSA-87. Each authority signs the same four CSRs. The 16 cells in a round share roots and requests.
2. A Go test overlay loads a temporary four-label configuration into `cmd/multirootca`. The real `authsign` handler receives valid HMAC-authenticated requests via `httptest`. No listener opens. The test checks each CSR signature, the issuer's signature algorithm and signature, the original subject key bytes, and the leaf's digital-signature and server-auth usages.
3. **Path** means the reader verified a two-certificate path for `leaf.example.test` and server authentication with just the selected root as a trust anchor. Go and CT use `Certificate.Verify`. OpenSSL uses `verify` with a private CA file, hostname and purpose.
4. **Key** means the reader decoded the leaf public key and re-encoded it to the exact DER SubjectPublicKeyInfo from the CSR. Go and CT use `MarshalPKIXPublicKey` when `PublicKey` is present. OpenSSL uses `x509 -pubkey` followed by `pkey -pubin`. A nil public key counts as missing. A parse error, changed key bytes or failed positive control stops the run.
5. **Both** requires both checks to pass on the same certificate. The CSV retains counts, so a rerun with fresh keys can be compared byte for byte. The replay keeps keys in temporary test directories or memory and removes the generated public fixtures on exit.

This is a local X.509 interoperability measurement. It covers the CT project's Go package in isolation. There were no submissions to public logs, browser trust decisions, TLS handshakes or tests of a live service. The counts describe this balanced set of algorithm pairs. Deployment prevalence is outside the scope of the measurement.

## Reproduce

Tested on Linux amd64 with Python 3.12, Git, a C compiler, OpenSSL 3.5.10 and two Go installations. Put Go 1.27.5 on `PATH` and set `GO126` to an absolute Go 1.26.6 executable, or install it as `go1.26.6`. The first build may fetch CT's Go module dependencies. CFSSL uses its vendored dependencies.

Run from this directory with clean checkouts outside the portfolio.

```sh
work=$(mktemp -d)
git clone -q --depth 1 --branch multirootca-mldsa-roots https://github.com/andrsbv/cfssl.git "$work/cfssl"
git clone -q --depth 1 --branch v1.5.0 https://github.com/google/certificate-transparency-go.git "$work/ct"
python3 replay.py "$work/cfssl" "$work/ct"
```

I repeated the run with fresh keys on clean checkouts. The CSV also matched when running `GOFIPS140=latest GODEBUG=fips140=on python3 replay.py "$work/cfssl" "$work/ct"`. These settings apply to the Go builds. OpenSSL used its ordinary configuration.

The script checks both Git revisions and compares the complete output with [results.csv](results.csv). If the CFSSL branch advances, fetch and check out the pinned commit `3707cb7fa97cfe973047c9b9250ae995a04bc586` in that clone. Use `--write` only to record a new complete run.

## DER ASCII

An ML-DSA-87 signature can put more than 9,000 characters on one line of a certificate dump. [My patch for google/der-ascii #33](https://github.com/google/der-ascii/pull/33) adds `der2ascii -wrap-hex`. Each line holds a complete hex literal of up to 32 bytes. The existing assembler already joins adjacent literals.

I reused the issuer matrix to produce 80 leaf certificates, 20 root certificates and 20 public keys. OpenSSL generated another 15 ML-KEM public keys, five per parameter set. For all **135 inputs**, the proposed tool's default text matched the original exactly. The original `ascii2der` recovered every input byte from both layouts in **270/270 round trips**.

| Local example | Longest line by default | With wrapping |
| --- | ---: | ---: |
| ML-DSA-44 issuer and leaf | 4,864 | 74 |
| ML-DSA-65 issuer and leaf | 6,642 | 74 |
| ML-DSA-87 issuer and leaf | 9,278 | 74 |
| ML-KEM-768 public key | 2,392 | 70 |

Lengths count ASCII bytes including indentation and excluding line endings. These are observations from five fresh sets. The option limits the payload per hex literal. Nesting, quoted text and other syntax can still produce longer lines.

[Replay code](wrap.py) · [Counts for all 27 groups](wrap.csv) · [Original request](https://github.com/google/der-ascii/issues/26)

The commands below use the CFSSL checkout from the previous section, Go 1.27.5 and OpenSSL 3.5.10. The replay builds both formatters and the original assembler from pinned sources, prints the observed lengths and checks the counts against the CSV.

```sh
git clone -q https://github.com/google/der-ascii.git "$work/original"
git -C "$work/original" checkout -q --detach 5d9afa7e1c505e66c7864822cafe581c38088e62
git clone -q --branch der2ascii-wrap-hex https://github.com/andrsbv/der-ascii.git "$work/proposed"
git -C "$work/proposed" checkout -q --detach f42de4f60de18ad73f0599c4dd6ecabc71019a53
python3 wrap.py "$work/cfssl" "$work/original" "$work/proposed"
```
