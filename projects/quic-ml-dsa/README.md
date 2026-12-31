# Can a smaller certificate take longer over QUIC?

Yes, in this simulation. Swapping a P-256 issuer and an ML-DSA-65 leaf **increased certificate size and halved the client’s connection time**. The server also signs the handshake with its leaf key, so the certificate alone leaves out a large part of the comparison.

[Source](flight_test.go) · [All 1,280 handshakes](results.csv) · [Replay checks](../../scripts/quic_preview.py)

## One controlled comparison

These five-round measurements use quic-go v0.67.0 and Go 1.27.5 with X25519MLKEM768, a directly trusted issuer and a simulated round-trip time (RTT) of 20 ms. The first two size columns are bytes. Each timing column sets the same initial packet size at both endpoints. Ranges in this table are for the 1,200-byte setting.

| Issuer → leaf | Certificate DER | Handshake signature | Dial at 1,200 B | Dial at 1,280 B |
| --- | ---: | ---: | ---: | ---: |
| P-256 → P-256 | 402–403 | 71–72 | 20 ms | 20 ms |
| P-256 → ML-DSA-65 | 2,284–2,286 | 3,309 | 40 ms | 20 ms |
| ML-DSA-65 → P-256 | 3,644 | 70–72 | 20 ms | 20 ms |
| ML-DSA-44 → ML-DSA-44 | 3,998 | 2,420 | 40 ms | 40 ms |
| ML-DSA-65 → ML-DSA-65 | 5,527 | 3,309 | 40 ms | 40 ms |
| ML-DSA-87 → ML-DSA-87 | 7,485 | 4,627 | 40 ms | 40 ms |

Every time in the table held for all five trials. In the second row the certificate and signature together took 5,593–5,595 bytes. In the third they took 3,714–3,716 bytes. Framing, other TLS messages and QUIC overhead are outside these two counts. Adding one intermediate to the third row raised the certificate total to 9,141 bytes and the client took 40 ms at both settings.

The [AWS s2n-quic discussion](https://github.com/aws/s2n-quic/issues/3493#issuecomment-8240351548) asked whether other implementations see an extra round trip with ML-DSA. In this setup each matched ML-DSA pair took two RTTs with a direct chain and hybrid key exchange, at both initial sizes and both RTTs. This experiment ran quic-go independently. It did not run s2n-quic or evaluate a change to its defaults.

## Method

- Generate five sets of fresh keys. Within a round, reuse each leaf key across four issuer algorithms. For each issuer, issue either a leaf directly or a leaf via one intermediate with the same algorithm as the root. The client trusts only that root. The server omits the root from its chain.
- Reuse each chain for both X25519 and X25519MLKEM768, both initial sizes and both 20 and 80 ms RTTs. That gives 160 chains, eight network settings per chain and 1,280 verified connections. These are paired observations on a balanced grid.
- Run QUIC v1 with TLS 1.3 inside Go's [virtual clock](https://pkg.go.dev/testing/synctest) and [quic-go simnet](https://github.com/quic-go/quic-go/tree/v0.67.0/testutils/simnet). The link has fixed symmetric latency, zero loss and no bandwidth cap. No sockets, external services, resumption or 0-RTT. The certificate validity interval covers the virtual clock.
- Time the client from entry to `quic.Dial` until it returns. Accept on the server and verify the negotiated group, version, application protocol and exact certificate chain. Virtual time excludes CPU cost. Results describe connection scheduling on this link.
- Count transmitted certificate DER separately from the signature in [TLS CertificateVerify](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4.3). A Go signer delegates to the normal implementation and records only the returned signature length. Private keys and individual signatures stay in memory.

Across all settings, **220/1,280** dials finished in exactly one RTT. Some longer dials took slightly more than two RTTs. All 1,280 one-RTT classifications matched across a fresh run, a race-detector run and a single-threaded scheduler run. ECDSA lengths and exact scheduling can vary.

The [QUIC address validation rule](https://www.rfc-editor.org/rfc/rfc9000.html#section-8.1) provides context for the AWS question. This study makes no attribution to a specific transport mechanism. An exploratory datagram counter failed a consistency check and was excluded. The CSV contains only the configured inputs, public component lengths and the directly measured client times.

## Reproduce

From this directory, use Go 1.27.5 and Python 3.11 or newer. The first build downloads dependencies listed in [go.mod](go.mod) and [go.sum](go.sum). The test runs entirely in memory.

```sh
go mod verify
go vet ./...
work=$(mktemp -d)
FLIGHT_CSV="$work/run.csv" go test -count=1 -v .
FLIGHT_CSV="$work/race.csv" go test -race -count=1 .
GOMAXPROCS=1 FLIGHT_CSV="$work/serial.csv" go test -count=1 .
python3 ../../scripts/quic_preview.py "$work/run.csv" "$work/race.csv" "$work/serial.csv"
```

The checker rejects missing or duplicate trials, checks that each reused chain keeps the same DER size and compares one-RTT outcomes case by case with the recorded data. It does not require identical random keys or identical microsecond values.
