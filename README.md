# Andrés Bohórquez

I study computer science at **ESPOL** and focus on **software security**. I test TLS connections, check post-quantum interoperability and build tools to audit GitHub Actions workflows. As an operational risk intern at **Banco Guayaquil**, I analyzed digital fraud and phishing.

[**Interactive portfolio**](https://andrsbv.github.io/andrsbv/) · [Experience](https://andrsbv.github.io/#experience) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

## Selected work

| Project | What you can test | Demo |
| --- | --- | --- |
| [Six-State Boundary](https://github.com/andrsbv/six-state-boundary) | Two optical channels have the same mean error. Move error between axes to see when their predictions diverge. | [Optical bench](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge) |
| [Boundary HTTP](https://github.com/andrsbv/boundary-http) | C++20, epoll and bounded workers. Compare two runs with similar deadline miss rates and very different streaks. | [Latency traces](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html?pair=3&us=10000#order) |
| [Workflow Trust Auditor](https://github.com/andrsbv/workflow-trust-auditor) | Follow a pull request title across four files and check how the fix keeps it out of shell code. [Report integrity tests](https://github.com/andrsbv/workflow-trust-auditor/blob/main/tests/test_output.py). | [Review the diff](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/#render/split) |

## Open source and experiments

**Netflix Zuul** · All 20 local TLS handshakes succeeded, but Zuul counted only 15. I [proposed a fix](https://github.com/Netflix/zuul/pull/2250) that records all 20, including the five with an optional client certificate missing. [Compare the two runs](https://andrsbv.github.io/andrsbv/#tls) · [Java test and data](projects/security-interop#tls-handshake-accounting).

**PQCrypto** · I [submitted interoperability tests](https://github.com/backbone-hq/pqcrypto/pull/26) for ML-DSA and ML-KEM. A [separate experiment](projects/security-interop#post-quantum-interoperability) verified 1,200 signatures and compared 400 shared secrets between PQCrypto and OpenSSL. [Explore the byte counts](https://andrsbv.github.io/andrsbv/#interop).

[![Three measurements from the D3, SciPy and HTTP studies. Histogram mismatches in 149 of 325 configurations, an odds ratio that should stay at four and deadline streaks of 14 and 7.](assets/measurements.svg)](https://andrsbv.github.io/andrsbv/#histogram)

**Metasploit** · I [proposed a fix for the documentation menu](https://github.com/rapid7/metasploit-framework/pull/22458). Closing a child folder could leave its contents hidden the next time the parent opened. [Replay the six failing sequences](https://andrsbv.github.io/andrsbv/#navigation) from a 217-case browser test.

**D3** · I [verified Fil’s proposed histogram fix](https://github.com/d3/d3-array/pull/296#issuecomment-7979121829) against Python’s binary search. The base misplaced 2,810 of 36,166 points with automatic limits. The proposed fix matched every reference result. [Try three numbers](https://andrsbv.github.io/andrsbv/#domains) · [Reproduce the comparison](projects/numerical-checks#when-the-maximum-becomes-a-cut).

**SciPy** · Increasing a table’s scale by one can turn an odds ratio of 4 into nearly −4. The [patch in my fork](https://github.com/andrsbv/scipy/commit/13e23d4394dc1a8c99e64d3a935b18be9d672181) passed all 107 tests in the affected module. [Find the first overflow](https://andrsbv.github.io/andrsbv/#ratios) · [Check the source and data](projects/numerical-checks#scipy-sample-odds-ratios).

[More projects](https://andrsbv.github.io/#projects) · [Automated checks](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml) · [Report an issue](https://github.com/andrsbv/andrsbv/issues)
