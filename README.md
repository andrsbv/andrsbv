# Andrés Bohórquez

I study computer science at **ESPOL** in Guayaquil, Ecuador. I build open-source tools for cryptography, software security and Linux systems. I’ve worked in technology risk at **Banco Guayaquil**, software engineering at **Solinal** and infrastructure support at **ESPOL**.

[Portfolio](https://andrsbv.github.io/andrsbv/) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

## Selected projects

### [Six-State Boundary](https://andrsbv.github.io/six-state-boundary/?seed=8)

Two quantum channels have **28% mean error** and the same Bell fidelity. Their individual error rates put them on opposite sides of the six-state secret-key threshold. Move between A and B [on the portfolio](https://andrsbv.github.io/andrsbv/#six), then open the atlas at the exact point where the sign changes.

[![Two channels with the same mean and margins of −0.008 and +0.019. Open the atlas.](assets/six-state.svg)](https://andrsbv.github.io/six-state-boundary/?seed=8)

**What would we miss by discarding six measurements?** I reanalyzed two published photon tomography tables. In Toronto the three matched settings give a positive margin, yet **all five readable controls conflict** with the model. In Waterloo one flag disappears when the error budget covers both tables. [Inspect the four counts behind that flag](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=waterloo&pair=YZ) and switch from 9 comparisons to 18.

[Three-page technical note](https://andrsbv.github.io/six-state-boundary/basis-checks.pdf) · [Methods and data](https://github.com/andrsbv/six-state-boundary/blob/main/docs/crossbasis.md) · [Análisis en español](https://andrsbv.github.io/six-state-boundary/crossbasis.html?lang=es) · [Audit a CSV](https://andrsbv.github.io/six-state-boundary/coincidences.html)

**Simulation.** Across 32 channels away from the boundary, a projected interval cut mean measurement cost by **6.46%** against Clopper–Pearson, short of the 10% target. One channel cost **36.44% more**. These results concern a model of asymptotic key distillation. They cannot certify a finite key.

[Paired simulation](https://andrsbv.github.io/six-state-boundary/?method=projected#study) · [Source](https://github.com/andrsbv/six-state-boundary)

### [Bitcoin Key-Reveal Lab](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html)

Two outputs match the supplied public key. A third matches only when you consider another encoding of the same point. Switch between **Exact bytes** and **Both encodings**, then trace each byte of the public-key hash back to its position in output 03.

The browser works locally with public test data. The Python CLI also inventories cryptographic APIs for post-quantum migration reviews. A key match alone cannot establish ownership or quantum safety.

[Source and CLI](projects/pq-readiness-radar) · [Exposure inventory](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/bitcoin-demo.html) · [Python crypto report](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html)

### [Workflow Trust Auditor](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/index.html)

A pull request title reaches a shell script three calls later. Walk through the four YAML files, isolate the changed lines and download the example patch. CI applies it to a temporary copy and checks that the original finding disappears.

The offline analyzer follows local workflow and composite action calls. It exports SARIF code flows, compares JSON baselines and lets reviewers group findings by file and resume a checklist offline.

[Source and CLI](https://github.com/andrsbv/workflow-trust-auditor) · [Try the review queue](https://andrsbv.github.io/andrsbv/demos/workflow-trust-auditor.html) · [Reproduce the patch](https://github.com/andrsbv/workflow-trust-auditor/blob/main/docs/composite-casebook.md#reproduce)

### [Boundary HTTP](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html)

I wrote a Linux HTTP server in C++20 to study slow clients, bounded queues and late worker completions. In two local runs, **3 of 1,000** requests exceeded 10 ms with four client threads and **453 of 1,000** with 24. At 10 ms, jump to the longest streak in B to see 15 consecutive misses. To cap streaks at three, the recorded runs require **20.518 ms**. [Try one microsecond less](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html#streaks).

[Source and benchmarks](https://github.com/andrsbv/boundary-http) · [Reactor design](https://github.com/andrsbv/boundary-http/blob/main/docs/architecture.md) · [Measurement notes](https://github.com/andrsbv/boundary-http/blob/main/docs/verification.md#latency-explorer)

## Background

B.S. Computer Science, ESPOL · Expected May 2028  
CompTIA Security+ · Cisco CCNA: Introduction to Networks · Spanish and English

I welcome small reproducible examples that break an assumption in these tools. [Open an issue](https://github.com/andrsbv/andrsbv/issues) with synthetic data and the result you expected.

[URL Triage](projects/url-triage) · [Security tools CI](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml)
