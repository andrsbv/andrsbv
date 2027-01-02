# Andrés Bohórquez

I study computer science at **ESPOL**. I test post-quantum TLS, signature verification and GitHub Actions security. I also study how optical measurements are reported. As an operational risk intern at **Banco Guayaquil**, I analyzed digital fraud and phishing.

[**Interactive portfolio**](https://andrsbv.github.io/andrsbv/) · [Experience](https://andrsbv.github.io/#experience) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

## Security contributions

| Project | Proposed change | Reproduce it |
| --- | --- | --- |
| [Cloudflare · CIRCL #778](https://github.com/cloudflare/circl/pull/778) | Test ML-KEM-768 and ML-KEM-1024 in both directions with Go. In a separate five-library run, all **1,280 cross-library exchanges** produced matching digests. | [Swap roles](https://andrsbv.github.io/andrsbv/demos/mlkem-interop.html?v=c92c2fd013) · [Code and data](projects/mlkem-interop) |
| [Google Cloud · AlloyDB #808](https://github.com/GoogleCloudPlatform/alloydb-java-connector/pull/808) | Skip Conscrypt for Java 25 updates starting at 25.0.5. Across **48 local TLS handshakes**, only one provider choice changed. Zulu 26.0.2.1 still needed Conscrypt. | [Compare eight runtimes](https://andrsbv.github.io/andrsbv/demos/alloydb-tls.html?v=3b0a2b66ff) · [Repeat the test](projects/alloydb-tls) |
| [AWS · Session Manager #173](https://github.com/aws/session-manager-plugin/pull/173) | Enable hybrid TLS in the plugin and ssmcli. Across local BoringSSL, OpenSSL and Go servers with hybrid support, selection rose from **0/180 to 180/180**. | [Compare handshakes](https://andrsbv.github.io/andrsbv/demos/ssm-tls.html?v=2af32f5ebc) · [Go + C++](projects/ssm-hybrid-tls) |
| [Cloudflare · CFSSL #1492](https://github.com/cloudflare/cfssl/pull/1492) | Add ML-DSA signing keys to `multirootca`. I issued **80 certificates** and compared path verification with public key decoding in OpenSSL, two Go versions and Google CT Go. | [Swap issuer and leaf](https://andrsbv.github.io/andrsbv/#certificates) · [Go + Python](projects/issuer-matrix) |
| [google/der-ascii #33](https://github.com/google/der-ascii/pull/33) | Wrap long hex literals on request. For an ML-DSA-87 certificate, the longest line fell from **9,278 characters to 74**. The original assembler reproduced every byte in 270 round trips. | [Replay with 135 DER inputs](projects/issuer-matrix#der-ascii) |
| [Apple · App Store Server Library](https://github.com/apple/app-store-server-library-python/pull/229) | Verify ES256 signatures and audiences in all seven signing cases. When a different test key signed the tokens, detection went from **2/7 to 7/7**. | [Compare the tests](https://andrsbv.github.io/andrsbv/#jws) · [Python](projects/jws-tests) |
| Netflix · [Zuul #2252](https://github.com/Netflix/zuul/pull/2252) and [#2250](https://github.com/Netflix/zuul/pull/2250) | Tested Zuul with both AWS clients in **640 local TLS connections**. With both metrics changes, Zuul recorded the negotiated group in **160/160** connections, including 40 hybrid handshakes. | [Compare TLS metrics](https://andrsbv.github.io/andrsbv/#tls-groups) · [Java + Go](projects/ssm-hybrid-tls/zuul) · [Certificate tests](https://andrsbv.github.io/andrsbv/#tls) |
| [PQCrypto](https://github.com/backbone-hq/pqcrypto/pull/26) | Test ML-DSA and ML-KEM against OpenSSL in both directions. A separate run checked **1,200 signatures** and **400 shared secrets**. | [Compare sizes](https://andrsbv.github.io/andrsbv/#interop) · [Python](projects/security-interop#post-quantum-interoperability) |

**QUIC and post-quantum signatures** · In [1,280 simulated connections](projects/quic-ml-dsa), the shorter certificate sometimes took longer. Swapping the issuer and leaf made one certificate larger and cut the client’s connection time from **40 to 20 ms**. [Swap the keys](https://andrsbv.github.io/andrsbv/#quic) · [Results for AWS s2n-quic #3493](https://github.com/aws/s2n-quic/issues/3493#issuecomment-8248248483)

**AWS JWT Verify** · I tested the [proposed ML-DSA verifier](https://github.com/awslabs/aws-jwt-verify/pull/300) in two Chromium builds. Version 158 verified all 30 ML-DSA cases. Version 143 reported no support at key import. [Try Web Crypto in your browser](https://andrsbv.github.io/andrsbv/#jwt-browser) · [Test patch and results](projects/jwt-browser) · [AWS #304](https://github.com/awslabs/aws-jwt-verify/issues/304#issuecomment-8248248685)

**Post-quantum keys** · After [checking 14 Swift Crypto examples](https://github.com/apple/swift-crypto/pull/511#issuecomment-8113631360), I compared how OpenSSL and Node.js export the same ML-KEM-768 seed. The OpenSSL CLI wrote **2,498 bytes** by default. Node.js wrote **86**. The BoringSSL build I tested read only the shorter encoding. [Compare 40 export paths](https://andrsbv.github.io/andrsbv/#keys) · [Reproduce the results](projects/pq-key-interop)

**NVIDIA cuQuantum** · The CUDA-Q benchmark computed [8,192 measurements](projects/nvidia-checks#cuda-q-benchmark-results) on two simulated qubits. All 24 calls returned empty results across sampling, expectation and amplitude modes. [Issue #233](https://github.com/NVIDIA/cuQuantum/issues/233)

**NVIDIA NVFlare** · I [reproduced a label that changed with site order](https://github.com/NVIDIA/NVFlare/issues/6081#issuecomment-8059488500) and [tested both signs of infinity](https://github.com/NVIDIA/NVFlare/issues/6081#issuecomment-8060180596). The label changed in 32 of 64 comparisons on the base and in zero with [Eruditi’s proposed fix](https://github.com/NVIDIA/NVFlare/pull/6135). [Reproduce the comparison](projects/nvidia-checks#nvflare-pr-6135) · [Replay the site swap](https://andrsbv.github.io/andrsbv/#nvflare) · [TLS parser tests](https://andrsbv.github.io/andrsbv/#nvidia)

## Selected work

| Project | What you can test | Demo |
| --- | --- | --- |
| [Six-State Boundary](https://github.com/andrsbv/six-state-boundary) | [Change one outcome label](https://andrsbv.github.io/six-state-boundary/pooling.html?source=illinois&code=010000) and see how combining 475,705 counts changes their apparent association. | [Optical bench](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge) · [Move one unit of weight](https://andrsbv.github.io/six-state-boundary/weights.html?source=illinois&give=YX&take=ZY&k=1591#transfer) |
| [Boundary HTTP](https://github.com/andrsbv/boundary-http) | C++20, epoll and bounded workers. Compare two runs with similar deadline miss rates and very different streaks. | [Latency traces](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html?pair=3&us=10000#order) |
| [Workflow Trust Auditor](https://github.com/andrsbv/workflow-trust-auditor) | Follow a pull request title across four files and check how the fix keeps it out of shell code. [Report integrity tests](https://github.com/andrsbv/workflow-trust-auditor/blob/main/tests/test_output.py). | [Review the diff](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/#render/split) |

## More open source work

**Metasploit** · I [proposed a fix for the documentation menu](https://github.com/rapid7/metasploit-framework/pull/22458). Closing a child folder could leave its contents hidden the next time the parent opened. [Replay the six failing sequences](https://andrsbv.github.io/andrsbv/#navigation) from a 217-case browser test.

[![Three measurements from the D3, SciPy and HTTP studies. Histogram mismatches in 149 of 325 configurations, an odds ratio that should stay at four and deadline streaks of 14 and 7.](assets/measurements.svg)](https://andrsbv.github.io/andrsbv/#histogram)

**D3** · I [verified Fil’s proposed histogram fix](https://github.com/d3/d3-array/pull/296#issuecomment-7979121829) against Python’s binary search. The base misplaced 2,810 of 36,166 points with automatic limits. The proposed fix matched every reference result. [Try three numbers](https://andrsbv.github.io/andrsbv/#domains) · [Reproduce the comparison](projects/numerical-checks#when-the-maximum-becomes-a-cut).

**SciPy** · Increasing a table’s scale by one can turn an odds ratio of 4 into nearly −4. The [patch in my fork](https://github.com/andrsbv/scipy/commit/13e23d4394dc1a8c99e64d3a935b18be9d672181) passed all 107 tests in the affected module. [Find the first overflow](https://andrsbv.github.io/andrsbv/#ratios) · [Check the source and data](projects/numerical-checks#scipy-sample-odds-ratios).

[More projects](https://andrsbv.github.io/#projects) · [Automated checks](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml) · [Report an issue](https://github.com/andrsbv/andrsbv/issues)
