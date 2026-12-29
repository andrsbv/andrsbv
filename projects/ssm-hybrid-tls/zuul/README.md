# What did Zuul negotiate, and what did it count?

[Explore the eight configurations](https://andrsbv.github.io/andrsbv/#tls-groups) · [Netflix Zuul #2252](https://github.com/Netflix/zuul/pull/2252)

I ran the AWS Session Manager plugin and ssmcli against a **local Netty server** built with Netflix Zuul's TLS factory and handshake handler. Netty reported the negotiated group for all 640 TLS 1.3 connections. Each client sent its first HTTP request. No AWS or Netflix service was contacted.

## Which group did the server select?

| AWS client build | Zuul's original list | Netty defaults via [Harini410’s #2238](https://github.com/Netflix/zuul/pull/2238) |
| --- | --- | --- |
| Original GOPATH build | 160 X25519 | 160 X25519 |
| [AWS #173](https://github.com/aws/session-manager-plugin/pull/173) | 160 X25519 | 160 X25519MLKEM768 |

In these builds, changing either side alone left every connection on X25519. Changing both gave the hybrid group in **160 of 160** connections. The four versions of the metrics handler agreed on the negotiated group for each client and server pair, as read directly from the live [Netty session](https://netty.io/4.2/api/io/netty/handler/ssl/OpenSslSession.html#getNamedGroup()).

## What could an operator see?

I left Zuul's optional named-group channel attribute unset. The server either did not ask for a client certificate or allowed the client to omit one. The clients sent no certificate in either case.

| Zuul handler | No certificate requested, 80 connections | Optional certificate absent, 80 connections |
| --- | --- | --- |
| Original | 80 events tagged `unknown` | 0 events |
| [Read the native session, #2252](https://github.com/Netflix/zuul/pull/2252) | 80 correct group tags | 0 events |
| [Handle an absent optional certificate, #2250](https://github.com/Netflix/zuul/pull/2250) | 80 events tagged `unknown` | 80 events tagged `unknown` |
| Both changes | 80 correct group tags | 80 correct group tags |

Each column includes 60 classical and 20 hybrid connections per handler. The tables summarize the **same** 640 trials. A missing event and an event tagged `unknown` are different observations. With the two changes together, all 160 connections in that subset produced exactly one success event with the negotiated group. The complete matrix is split by [Go 1.26.6](go1.26.6.csv) and [Go 1.27.5](go1.27.5.csv).

## How the comparison works

- [replay.sh](../replay.sh) builds both binaries at AWS revision [51c5a46](https://github.com/aws/session-manager-plugin/commit/51c5a46755fc4c41e13e7fe30e0cc94008973c24), then repeats the build with the two directives in [hybrid.patch](../hybrid.patch). The runner checks each binary's embedded `tlsmlkem` setting.
- [compare.py](compare.py) compiles the two versions of `BaseSslContextFactory` and four versions of `SslHandshakeInfoHandler` separately. It verifies the three-way merge of the two independent handler changes and starts a fresh JVM per factory and handler pair. Other Zuul classes come from zuul-core 4.1.9. The server uses Netty 4.2.18.Final and tcnative BoringSSL 2.0.84.Final on Linux x86-64.
- [Loopback.java](Loopback.java) binds only to 127.0.0.1. It uses a temporary certificate, a fresh metrics registry and a new AWS client process with an isolated home, dummy values and EC2 metadata disabled. The server checks the WebSocket upgrade or the SDK StartSession request and stops before sending any response. It records no request contents.
- Each row covers five runs. The runner rejects any disagreement within a row. `negotiated` comes from Netty. `metadata` comes from Zuul's handshake info. `tag` comes from the Spectator success counter. A blank tag with zero events means there was no counter. The literal `unknown` means the counter existed without a group name.

This measures the selected classes in a local fixture. The counts describe a balanced set of configurations. They do not estimate production traffic, latency or the deployment state of any service.

## Reproduce

Use Linux x86-64, Bash, Git, Make, tar, Python 3.12, OpenSSL 3.5 and a JDK 21 with `java` and `javac` on PATH. Run once per Go version from this directory. The checkout must contain the pinned AWS revision.

```sh
git clone https://github.com/aws/session-manager-plugin.git
bash ../replay.sh ./session-manager-plugin --zuul > results.csv
```

The script checks the CSV against the matching recorded version. It fetches 36 inputs over HTTPS and verifies the hashes in [the shared manifest](../../security-interop/inputs.sha256) and [the additional manifest](inputs.sha256) before compilation. To repeat without downloads, set `ZUUL_INPUTS` to an absolute directory holding the 36 files named by their SHA-256 digests. The temporary build and certificate are removed on exit.
