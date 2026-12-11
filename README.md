# Andrés Bohórquez

I study computer science at **ESPOL** in Guayaquil, Ecuador. I build open-source tools for security reviews and Linux systems. I’ve worked on risk reporting at **Banco Guayaquil**, application development at **Solinal** and infrastructure support at **ESPOL**.

[Portfolio](https://andrsbv.github.io/andrsbv/) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

## Selected projects

<p>
  <a href="https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html"><img width="32%" src="assets/key-match.svg" alt="Open the Bitcoin Key-Reveal Lab"></a>
  <a href="https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/index.html"><img width="32%" src="assets/workflow.svg" alt="Follow a GitHub Actions input"></a>
  <a href="https://andrsbv.github.io/andrsbv/demos/boundary-latency.html"><img width="32%" src="assets/latency.svg" alt="Explore Boundary HTTP latency measurements"></a>
</p>

### [Bitcoin Key-Reveal Lab](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html)

Two outputs match the supplied public key. A third matches only when you consider another encoding of the same point. Switch between **Exact bytes** and **Both encodings**, then inspect output 03 to see the hashes that explain the difference.

The browser works locally with public test data. The Python CLI also inventories cryptographic APIs for post-quantum migration reviews. A key match alone cannot establish ownership or quantum safety.

[Source and CLI](projects/pq-readiness-radar) · [Exposure inventory](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/bitcoin-demo.html) · [Python crypto report](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html)

### [Workflow Trust Auditor](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/index.html)

A pull request title reaches a shell script three calls later. Walk through the four YAML files and download the example patch. CI applies it to a temporary copy and checks that the original finding disappears.

The offline analyzer follows local workflow and composite action calls. It exports SARIF code flows, compares JSON baselines and lets reviewers save their place in an HTML report.

[Source and CLI](https://github.com/andrsbv/workflow-trust-auditor) · [Try the review queue](https://andrsbv.github.io/andrsbv/demos/workflow-trust-auditor.html) · [Reproduce the patch](https://github.com/andrsbv/workflow-trust-auditor/blob/main/docs/composite-casebook.md#reproduce)

### [Boundary HTTP](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html)

I wrote a Linux HTTP server in C++20 to study slow clients, bounded queues and late worker completions. In two local runs, **3 of 1,000** requests exceeded 10 ms with four client threads and **453 of 1,000** with 24. Choose **99%** to find the smallest time budget that covers that share of requests in both runs, or load your own recordings.

[Source and benchmarks](https://github.com/andrsbv/boundary-http) · [Reactor design](https://github.com/andrsbv/boundary-http/blob/main/docs/architecture.md) · [Measurement notes](https://github.com/andrsbv/boundary-http/blob/main/docs/verification.md#latency-explorer)

## Background

B.S. Computer Science, ESPOL · Expected May 2028  
CompTIA Security+ · Cisco CCNA: Introduction to Networks · Spanish and English

I welcome small reproducible examples that break an assumption in these tools. [Open an issue](https://github.com/andrsbv/andrsbv/issues) with synthetic data and the result you expected.

[URL Triage](projects/url-triage) · [Security tools CI](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml)
