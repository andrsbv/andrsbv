# Andrés Bohórquez

I study computer science at **ESPOL** in Guayaquil, Ecuador. I build open-source tools for cryptography, software security and Linux systems. I’ve worked in technology risk at **Banco Guayaquil**, software engineering at **Solinal** and infrastructure support at **ESPOL**.

[Try the five projects](https://andrsbv.github.io/andrsbv/) · [About me](https://andrsbv.github.io/) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

## Selected projects

### [Six-State Boundary](https://andrsbv.github.io/six-state-boundary/)

Two quantum channels have the same **28% mean error** and the same Bell fidelity. Only one permits a positive secret-key rate in this asymptotic model. Turn the dial to move error from X to Z, or [open it at the threshold](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge).

[![Six-State Boundary. At a mean error of 28%, channel A has a margin of −0.008 and B has a margin of +0.019. The margin crosses zero about 1.68858 percentage points from A.](assets/six-state.svg)](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge)

[Try the rounding experiment](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=1.69&tol=0.005#precision). At a shift of 1.69 points the calculated margin is positive. Allow half a hundredth of a point in each control and both signs become possible. These bounds describe the model under rounding. They cannot certify a finite secret key.

[Compare two published coincidence tables](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=toronto#marginals). Fix one analyzer and change the other. Six Waterloo contrasts include equal odds. Four Toronto contrasts exclude them under the sampling model, with two more unavailable. The [analysis plan and counts](https://github.com/andrsbv/six-state-boundary/blob/main/docs/marginals.md) document the assumptions and missing data.

[Compare A and B in the atlas](https://andrsbv.github.io/six-state-boundary/atlas.html?pin=0.23,0.28,0.33&seed=8) · [Pulse study](https://andrsbv.github.io/six-state-boundary/pulse.html) · [Check a CSV](https://andrsbv.github.io/six-state-boundary/crossbasis.html?source=local) · [Published data](https://andrsbv.github.io/six-state-boundary/basis-checks.pdf) · [Simulation](https://andrsbv.github.io/six-state-boundary/atlas.html?method=projected#study) · [Source](https://github.com/andrsbv/six-state-boundary) · [Demo en español](https://andrsbv.github.io/six-state-boundary/?lang=es)

### [Bitcoin Key-Reveal Lab](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html?byte=3)

Two outputs match the supplied public key. A third matches when you encode the same point in 65 bytes. Compare the hashes of both encodings. **79 of 160 bits** differ, including five in byte 3. Switch between **Exact bytes** and **Both encodings** to see why the third match appears.

The lab runs locally with public test data. The Python CLI also inventories cryptographic APIs for post-quantum migration reviews. A key match alone cannot establish ownership or quantum safety.

[Source and CLI](projects/pq-readiness-radar) · [Exposure inventory](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/bitcoin-demo.html) · [Python crypto report](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html)

### [Workflow Trust Auditor](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/#entry/diff)

Follow a pull request title through four YAML files. The casebook shows what each file receives and passes on. [Compare the three-line patch](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/#render/split) that moves the title into an environment variable. CI applies it to a temporary copy and checks that the original finding disappears.

The offline analyzer follows local workflow and composite action calls, exports SARIF code flows and compares JSON baselines.

[Source and CLI](https://github.com/andrsbv/workflow-trust-auditor) · [Try the review queue](https://andrsbv.github.io/andrsbv/demos/workflow-trust-auditor.html) · [Reproduce the patch](https://github.com/andrsbv/workflow-trust-auditor/blob/main/docs/composite-casebook.md#reproduce)

### [Boundary HTTP](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html)

I wrote a Linux HTTP server in C++20 to study slow clients, bounded queues and late worker completions. In two local runs, **3 of 1,000** requests exceeded 10 ms with four clients and **453 of 1,000** with 24. [At 3.2 ms](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html?us=3200) the gap in completion rates was widest, at 98.3% versus 5.9%. To cap streaks at three misses, the recorded runs require [20.518 ms](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html?us=20518#streaks).

[Compare streak lengths](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html?us=10000#order). At 10 ms, the 24-client run had a streak of 15 misses. Of all placements with the same number of misses, 0.3340% have a streak at least that long. The [Python module](https://github.com/andrsbv/boundary-http/blob/main/tools/streaks.py) works with any sequence of booleans.

[Source and benchmarks](https://github.com/andrsbv/boundary-http) · [Reactor design](https://github.com/andrsbv/boundary-http/blob/main/docs/architecture.md) · [Measurement notes](https://github.com/andrsbv/boundary-http/blob/main/docs/verification.md#latency-explorer)

### [URL Triage](https://andrsbv.github.io/andrsbv/projects/url-triage/docs/review.html)

Sort the offline report by score and highlight the host in each address. The six indicators in record 02 explain its 70 points. The score helps prioritize review and cannot establish safety. [Generate a report](projects/url-triage) without visiting the links.

## Numerical reproducibility

[Large-count regression for SciPy](https://github.com/andrsbv/six-state-boundary/tree/main/experiments/upstream). A sample odds ratio of 4 becomes negative when a signed 64-bit cross-product overflows. The reproducer, two tests and a proposed fix are available for review. This patch has not been submitted upstream.

## Background

B.S. Computer Science at ESPOL, expected May 2028. My studies include Cisco’s Introduction to Networks and CompTIA Security+. I speak Spanish and English.

I welcome small reproducible examples that break an assumption in these tools. [Open an issue](https://github.com/andrsbv/andrsbv/issues) with synthetic data and the result you expected.

[Security tools CI](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml)
