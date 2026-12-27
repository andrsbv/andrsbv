# Does the Session Manager plugin negotiate hybrid TLS?

[Compare the 12 scenarios](https://andrsbv.github.io/andrsbv/demos/ssm-tls.html?v=66d46aacb4) · [Go test harness](probe.go) · [Build change](hybrid.patch)

A recent Go toolchain alone didn't answer this question. In [AWS Session Manager #168](https://github.com/aws/session-manager-plugin/issues/168), [ataraxia937](https://github.com/ataraxia937) traced the plugin's build settings to GOPATH mode and suggested a directive in each main package. I tested the proposal by running both AWS clients against local TLS servers and measuring what they actually negotiated.

**In 20 connections to a server supporting both X25519 and X25519MLKEM768, the original builds negotiated X25519 every time. The patched builds negotiated the hybrid group in all 20.** Each initial client flight grew by 1,222 bytes. This cost was the same even when the peer supported only a classical group.

## What changed

I built the [plugin and ssmcli at 51c5a46](https://github.com/aws/session-manager-plugin/tree/51c5a46755fc4c41e13e7fe30e0cc94008973c24) with the repository's [GOPATH layout and Linux build flags](https://github.com/aws/session-manager-plugin/blob/51c5a46755fc4c41e13e7fe30e0cc94008973c24/makefile). The second build adds `//go:debug tlsmlkem=1` to each entry point. Comparing `go version -m` across each pair showed that only `tlsmlkem` changed in `DefaultGODEBUG`. The clients ran without a runtime `GODEBUG` override. [Go documents the build-time settings here](https://go.dev/doc/godebug).

| Toolchain | Client | Original bytes | Patched bytes | Increase |
| --- | --- | ---: | ---: | ---: |
| [Go 1.26.6](go1.26.6.csv) | Plugin | 273 | 1,495 | 1,222 |
| Go 1.26.6 | ssmcli | 291 | 1,513 | 1,222 |
| [Go 1.27.5](go1.27.5.csv) | Plugin | 332 | 1,554 | 1,222 |
| Go 1.27.5 | ssmcli | 350 | 1,572 | 1,222 |

The byte counts include TLS record headers through the initial ClientHello. They exclude any later ClientHello and the IP and TCP headers. Each client sent the same initial byte count to all three server configurations.

## When the server asks twice

A HelloRetryRequest asks the client for another key share. The handshake can still succeed. I recorded this separately from the negotiated group. Each cell below counts retries in ten completed connections, five per binary.

| Server groups | Go 1.26.6 original | Go 1.26.6 patched | Go 1.27.5 original | Go 1.27.5 patched |
| --- | ---: | ---: | ---: | ---: |
| X25519MLKEM768 and X25519 | 0 | 0 | 10 | 0 |
| X25519 only | 0 | 0 | 10 | 10 |
| P-384 only | 10 | 10 | 0 | 0 |

All 80 connections to the two classical servers selected the server's sole group. The patch left the retry counts on those servers unchanged. The Go 1.27.5 runs against the hybrid-capable server show why it helps to record both the initial message size and the number of round trips. The larger first message avoided a second ClientHello in that configuration.

## Reproduce on Linux

Use Git, Bash, Make, tar and Go 1.26.6 or 1.27.5. Run the commands from this directory with the desired Go version on PATH. The checkout must contain the pinned commit.

```sh
git clone https://github.com/aws/session-manager-plugin.git
bash replay.sh ./session-manager-plugin
```

After cloning, [replay.sh](replay.sh) runs offline using the vendored dependencies. It extracts the pinned source to a temporary directory, builds the two original binaries, applies the patch there and rebuilds. It prints the results and compares them with the CSV for that toolchain. A second clean run reproduced both files byte for byte on Linux x86-64.

Each run covers 2 binaries × 2 builds × 3 server configurations × 5 processes = 60 connections per Go version. Each client trusts a temporary certificate for 127.0.0.1. The server reads the plugin's WebSocket upgrade or the CLI's StartSession request over TLS 1.3, then stops the client before any session starts. The server has its own explicit hybrid setting so its build environment cannot silently remove the test group from the Go 1.26 defaults.

The browser replays these measurements. It sends no requests to AWS. These local builds do not establish how a particular AWS endpoint, published binary or network middlebox will behave.
