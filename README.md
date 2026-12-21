# Andrés Bohórquez

I build **Linux systems, security tools and scientific software**. I study computer science at ESPOL in Guayaquil, Ecuador. I’ve worked in risk analysis at Banco Guayaquil and software engineering at Solinal.

[Interactive portfolio](https://andrsbv.github.io/andrsbv/) · [Experience](https://andrsbv.github.io/#experience) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

## Can reordering a JSON file change a quantum state estimate?

I replayed two published tables through KwiatLab’s tomography software. Changing only the order of the records pushed **104 of 112 fits** past a matrix entry tolerance of 0.0001. With the proposed detector sort in [KwiatLab PR 71](https://github.com/KwiatLab/Quantum-Tomography/pull/71), all 112 matched their references.

[![Four photon counts routed to detector pairs. The base exceeded the 0.0001 tolerance in 104 of 112 files. The proposed revision exceeded it in none.](assets/detector-order.svg)](https://andrsbv.github.io/six-state-boundary/detectors.html?order=0231)

I also found a separate case where two outcomes claim the same detector IDs. My [validation patch and regression tests](https://github.com/andrsbv/six-state-boundary/blob/main/experiments/detectors/unique-detectors.patch) catch both file orders.

[Replay a file](https://andrsbv.github.io/six-state-boundary/detectors.html?order=0231) · [Reproduce the results](https://github.com/andrsbv/six-state-boundary/blob/main/docs/detectors.md) · [Explorar en español](https://andrsbv.github.io/six-state-boundary/detectors.html?lang=es)

## Selected projects

| Project | Engineering work | Try it |
| --- | --- | --- |
| [Six-State Boundary](https://github.com/andrsbv/six-state-boundary) | Python and JavaScript experiments on optical measurements, uncertainty and quantum channels. | [Optical bench](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge) |
| [Boundary HTTP](https://github.com/andrsbv/boundary-http) | C++20 Linux server with an epoll reactor, bounded workers and 14 recorded runs. Two 1,000-request runs missed a 10 ms target 402 and 406 times. Their longest streaks were **14 and 7**. | [Compare runs](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html?pair=3&us=10000#order) |
| [Workflow Trust Auditor](https://github.com/andrsbv/workflow-trust-auditor) | Offline analysis of GitHub Actions. Follow one input across four YAML files and verify the fix in CI. | [Inspect the diff](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/#render/split) |
| [PQ Readiness Radar](projects/pq-readiness-radar) | Python inventory of cryptographic APIs and local checks of public key encodings with test data. | [Key encoding lab](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html?byte=3) |
| [URL Triage](projects/url-triage) | Explainable URL scoring and offline reports that never visit the links. | [Review a sample](https://andrsbv.github.io/andrsbv/projects/url-triage/docs/review.html) |

## Contributions and patches

- **Merged in Suplaier Baier API** · [Reward levels and registration reports](https://github.com/emjorome/suplaier-baier-api/pull/3) and [discount redemption](https://github.com/emjorome/suplaier-baier-api/pull/5). MySQL schema changes, stored procedures and integrity constraints.
- **Merged in ProyectoLp** · [Parser and semantic analysis](https://github.com/IsmaelYumi/ProyectoLp/pull/1). Aligned the grammars and fixed how the compiler reports undeclared variables.
- **SciPy regression** · [Large-count regression](https://github.com/andrsbv/six-state-boundary/tree/main/experiments/upstream). A table with sample odds ratio 4 returned a negative value after integer overflow. The patch and tests are in my repository for human review before submission.

B.S. in Computer Science, ESPOL · Expected May 2028 · Spanish and English

[CI results](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml) · [Report an issue](https://github.com/andrsbv/andrsbv/issues)
