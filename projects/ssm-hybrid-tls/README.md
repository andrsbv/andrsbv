# Does the Session Manager plugin negotiate hybrid TLS?

[Compare the handshakes](https://andrsbv.github.io/andrsbv/demos/ssm-tls.html?v=2af32f5ebc) · [Go harness](probe.go) · [OpenSSL and BoringSSL servers](native/peer.cc) · [Build change](hybrid.patch)

In [AWS Session Manager #168](https://github.com/aws/session-manager-plugin/issues/168), ataraxia937 traced the plugin's TLS defaults to its GOPATH build and suggested a directive in each main package. I built both AWS clients and ran them against three local TLS 1.3 servers to check which group each server selected.

**With hybrid key exchange available, the original clients negotiated X25519MLKEM768 in 0 of 180 connections. The patched clients negotiated it in 180 of 180, all without a retry.** The first client flight grew by 1,222 bytes even on servers that only accepted a classical group. All 240 connections to those servers completed.

## What changing the order revealed

I kept X25519MLKEM768 first, then swapped X25519 and P-384 in the server configuration. The table shows the outcome for the original binaries. Each cell covers ten connections, five from the plugin and five from ssmcli. A retry means the server requested a second ClientHello.

| Client toolchain | Classical group order | Google BoringSSL | OpenSSL | Go |
| --- | --- | --- | --- | --- |
| Go 1.26.6 | X25519, P-384 | X25519 | X25519 | X25519 |
| Go 1.26.6 | P-384, X25519 | P-384 with retry | X25519 | X25519 |
| Go 1.27.5 | X25519, P-384 | X25519 with retry | P-384 | P-384 |
| Go 1.27.5 | P-384, X25519 | P-384 | P-384 | P-384 |

Only BoringSSL changed its selection when I swapped the two classical groups. In these builds, changing the order removed the extra round trip for one Go version and introduced it for the other. Every TLS handshake still completed. The [BoringSSL selection loop](https://github.com/google/boringssl/blob/f24cd3cd5e22fcfda0080cfe2da127db5b26e8d3/ssl/extensions.cc#L209-L257) walks the configured groups in order. The native test uses plain colon-separated lists, without equal-preference flags. This result is specific to these configurations.

## What changed in the client

Both builds use the [same AWS source](https://github.com/aws/session-manager-plugin/tree/51c5a46755fc4c41e13e7fe30e0cc94008973c24), the [repository's GOPATH layout](https://github.com/aws/session-manager-plugin/blob/51c5a46755fc4c41e13e7fe30e0cc94008973c24/makefile) and the same Linux linker flags. The patch adds `//go:debug tlsmlkem=1` to each entry point. Only `tlsmlkem` changed in the embedded `DefaultGODEBUG` settings within each pair. The clients ran without a runtime `GODEBUG` override. [Go documents these settings here](https://go.dev/doc/godebug).

| Toolchain | Client | First flight, original | First flight, patched |
| --- | --- | ---: | ---: |
| Go 1.26.6 | Plugin | 273 B | 1,495 B |
| Go 1.26.6 | ssmcli | 291 B | 1,513 B |
| Go 1.27.5 | Plugin | 332 B | 1,554 B |
| Go 1.27.5 | ssmcli | 350 B | 1,572 B |

Go counts bytes consumed at the first ClientHello. The C++ servers count the first ClientHello and its TLS record headers via the library message callback. The measurements agreed on every paired configuration. They exclude later messages and TCP/IP headers.

## Recorded results

| Client toolchain | Go server | OpenSSL 3.5.10 | BoringSSL f24cd3c |
| --- | --- | --- | --- |
| Go 1.26.6 | [CSV](go1.26.6.csv) | [CSV](native/openssl-go1.26.6.csv) | [CSV](native/boringssl-go1.26.6.csv) |
| Go 1.27.5 | [CSV](go1.27.5.csv) | [CSV](native/openssl-go1.27.5.csv) | [CSV](native/boringssl-go1.27.5.csv) |

Each CSV contains 2 clients × 2 builds × 5 server configurations × 5 fresh processes, or 100 handshakes. The Go server uses the same toolchain as the client. Only Go records the client's advertised hybrid group directly, so the native CSVs leave `offered_hybrid` blank. All three implementations record the selected group, first flight size and retry independently.

| CSV label | Configured group list in order |
| --- | --- |
| `hybrid-capable` | X25519MLKEM768, X25519 |
| `hybrid+P384` | X25519MLKEM768, X25519, P-384 |
| `hybrid+P384-first` | X25519MLKEM768, P-384, X25519 |
| `X25519-only` | X25519 |
| `P384-only` | P-384 |

## Reproduce on Linux

For the Go server alone, use Git, Bash, Make, tar and Go 1.26.6 or 1.27.5. Run from this directory.

```sh
git clone https://github.com/aws/session-manager-plugin.git
bash replay.sh ./session-manager-plugin
```

For all three servers, also install CMake, Ninja, a C++17 compiler and OpenSSL 3.5 headers and libraries. Build BoringSSL once, then run the last command with each Go toolchain on PATH.

```sh
git clone https://github.com/google/boringssl.git
git -C boringssl checkout --detach f24cd3cd5e22fcfda0080cfe2da127db5b26e8d3
peers=$(mktemp -d)
bash native/build.sh ./boringssl "$peers"
bash replay.sh ./session-manager-plugin "$peers"
```

[replay.sh](replay.sh) extracts the pinned AWS source to a temporary directory, builds the original clients with vendored dependencies, applies the patch there and rebuilds. It prints the Go results and compares each available CSV with its recorded reference. A clean rebuild reproduced all six files byte for byte on Linux x86-64.

The clients trust a temporary certificate for 127.0.0.1. Each native server receives a single accepted loopback connection and an ephemeral test key through local process handles. The harness checks the plugin's WebSocket upgrade or the CLI's StartSession request, then stops the client before any session starts. No AWS account is needed. These tests measure locally built clients and local servers. Production endpoints, published binaries, network middleboxes and application latency are outside the experiment.
