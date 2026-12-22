# Andrés Bohórquez

I build Linux servers in **C++** and tools for scientific computing and security in **Python**. I study computer science at ESPOL in Guayaquil, Ecuador. My internships covered risk analysis at Banco Guayaquil and software engineering at Solinal.

[Interactive portfolio](https://andrsbv.github.io/andrsbv/) · [Experience](https://andrsbv.github.io/#experience) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

## Can a bad file produce the right photon counts?

I found a case in KwiatLab’s tomography importer where two outcomes could claim the same detector pair. Swapping those two rows changed the first count from **40,230 to 150**. The total stayed the same.

[![The Illinois ZZ example switches the first two counts when the rows are reversed. Of 5,184 trials with a deliberately duplicated pair, 3,888 changed the counts and 1,296 preserved them.](assets/detector-collision.svg)](https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate)

I compared the importer with and without my patch using two published tables and synthetic detector IDs. [My proposed check in #91](https://github.com/KwiatLab/Quantum-Tomography/pull/91) rejected all 5,184 malformed cases and preserved all 432 valid controls.

[**Swap the rows**](https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate) · [Try all 24 orders](https://andrsbv.github.io/andrsbv/#contributions) · [Reproduce the results](https://github.com/andrsbv/six-state-boundary/blob/main/docs/detectors.md#checking-for-duplicate-detector-ids) · [Probar en español](https://andrsbv.github.io/six-state-boundary/detectors.html?mode=duplicate&lang=es)

## Selected projects

| Project | Engineering work | Demo |
| --- | --- | --- |
| [Six-State Boundary](https://github.com/andrsbv/six-state-boundary) | Optical measurement tools in Python and JavaScript. Explore how one missing measurement changes a result. | [Remove a measurement](https://andrsbv.github.io/six-state-boundary/residuals.html?source=toronto&omit=ZY) |
| [Boundary HTTP](https://github.com/andrsbv/boundary-http) | C++20 server with epoll and bounded workers. Two runs had similar rates of requests over 10 ms. The longest streaks were 14 and 7 requests. | [Compare traces](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html?pair=3&us=10000#order) |
| [Workflow Trust Auditor](https://github.com/andrsbv/workflow-trust-auditor) | Trace an input across four GitHub Actions files and check the proposed fix offline. | [Inspect the diff](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/#render/split) |

More tools · [URL Triage](projects/url-triage) · [PQ Readiness Radar](projects/pq-readiness-radar)

## Open source

- **KwiatLab / Quantum-Tomography** · I [tested 112 input files](https://github.com/KwiatLab/Quantum-Tomography/pull/71#issuecomment-7900875827) for [Timur Javid’s merged fix](https://github.com/KwiatLab/Quantum-Tomography/pull/71). All 112 fits stayed within tolerance. I also submitted a [NumPy scoring fix](https://github.com/KwiatLab/Quantum-Tomography/pull/90) and [checked 136 optical cases](https://github.com/andrsbv/six-state-boundary/blob/main/docs/residuals.md).
- **Suplaier Baier API** · Merged MySQL changes for [reward levels and reports](https://github.com/emjorome/suplaier-baier-api/pull/3) and [discount redemption](https://github.com/emjorome/suplaier-baier-api/pull/5).
- **ProyectoLp** · Merged [parser and semantic analysis fixes](https://github.com/IsmaelYumi/ProyectoLp/pull/1) for grammar consistency and undeclared variables.

[Research notes and local patches](https://andrsbv.github.io/andrsbv/#contributions) · [CI results](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml) · [Report an issue](https://github.com/andrsbv/andrsbv/issues)
