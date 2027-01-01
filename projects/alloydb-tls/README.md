# Which Java releases can use hybrid TLS without Conscrypt?

[Compare the three settings](https://andrsbv.github.io/andrsbv/demos/alloydb-tls.html?v=3b0a2b66ff) · [Google Cloud AlloyDB PR #808](https://github.com/GoogleCloudPlatform/alloydb-java-connector/pull/808) · [Paired results](providers.csv)

On Zulu 25.0.5.1, the connector's `AUTO` setting still loaded Conscrypt even though the built-in provider could negotiate `X25519MLKEM768`. The proposed change keeps SunJSSE for that update. Treating every Java version above 25.0.5 the same would miss the next row. **Zulu 26.0.2.1 still needed Conscrypt in this experiment.**

| Java runtime | AUTO before | AUTO with PR #808 | JDK only | Conscrypt only |
| --- | --- | --- | --- | --- |
| 8u514, 11.0.33.1, 17.0.21.1, 21.0.13.1 | Conscrypt | Conscrypt | Failed | Passed |
| 25.0.4.1 | Conscrypt | Conscrypt | Failed | Passed |
| 25.0.5.1 | Conscrypt | **SunJSSE** | Passed | Passed |
| 26.0.2.1 | Conscrypt | Conscrypt | Failed | Passed |
| 27.0.1.1 | SunJSSE | SunJSSE | Passed | Passed |

Each revision had **8/8 successful AUTO handshakes**, 2/8 in JDK mode and 8/8 with explicit Conscrypt. In all 24 pairs the handshake outcome stayed the same. Only the selected provider on 25.0.5.1 in AUTO changed. The difference follows the [backport in Java 25.0.5](https://www.oracle.com/java/technologies/javase/25-0-5-relnotes.html) of [JEP 527](https://openjdk.org/jeps/527).

## What was measured

[ProviderCheck.java](ProviderCheck.java) calls the connector's actual `ConnectionSocket.selectProvider` in a fresh JVM for each revision and runtime, starting with AUTO. The probe uses the selected provider for the TLS context and PKIX trust manager. It trusts only the temporary localhost certificate and verifies the server name.

The server is OpenSSL 3.5.10 on IPv4 loopback with TLS 1.3 and only `X25519MLKEM768` enabled. The single-group restriction makes handshake success informative even though JSSE does not report the negotiated group. A peer offering classical groups could produce a different outcome. The two explicit modes serve as controls. Each CSV row pairs one connection on the [base](https://github.com/GoogleCloudPlatform/alloydb-java-connector/commit/d29d9e5ac836aaa744eb14277f56730f76987a02) with one on the [proposed revision](https://github.com/andrsbv/alloydb-java-connector/commit/9c66edfc7daafbc8c4e2ad1a7977f889143e4f80).

The test covers client provider selection and a server-authenticated TLS handshake. It does not contact an AlloyDB instance, exercise client certificate authentication or measure speed. Vendor builds and policy settings may differ. The connector still uses a version rule.

## Reproduce

I built the connector on Linux x86-64 with JDK 21, Maven 3.10.2 and Conscrypt 2.8.0. The replay uses Python 3.12, the JDK 21 compiler and OpenSSL 3.5.10. I used Debian OpenJDK for 21 and Azul Zulu for the other seven runtimes.

From this directory, build the exact revision and generate its Surefire classpath with

```sh
work=$(mktemp -d)
git -C "$work" init -q
git -C "$work" fetch --depth=2 https://github.com/andrsbv/alloydb-java-connector.git 9c66edfc7daafbc8c4e2ad1a7977f889143e4f80
git -C "$work" checkout -q --detach FETCH_HEAD
(cd "$work" && ./mvnw test -B -ntp -Pcoverage -Dclirr.skip=true -Denforcer.skip=true)
python replay.py "$work" java > local.csv
```

Supply additional Java executables to compare installed runtimes. For example, set the two environment variables to your local Java homes and run

```sh
python replay.py "$work" "$JAVA_25_0_5_HOME/bin/java" "$JAVA_26_HOME/bin/java" > pair.csv
```

[replay.py](replay.py) compiles both versions of `ConnectionSocket.java` with the same Maven dependencies, keeping each ahead of the compiled connector on its own classpath. It removes the temporary certificate, private key and probe classes when finished. The script stops on an unexpected TLS exception, an AUTO or Conscrypt handshake failure, a changed handshake outcome, or any change to the two explicit modes. Recent Java versions can print native access warnings when the explicit Conscrypt control runs.

The connector's 182 unit tests passed on JDK 21. I separately ran `ConnectionSocketTest`, `ConnectionSocketConscryptTest` and `ConnectionConfigTest` on each of the eight runtimes. All 52 tests in that subset passed on each runtime.
