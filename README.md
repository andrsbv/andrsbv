# Andrés Bohórquez

### Security you can trace. Failure you can reproduce.

Computer Science student at **ESPOL**, based in Guayaquil, Ecuador. I work across security, backend development and infrastructure, with experience in technology risk at **Banco Guayaquil**, software engineering at **Solinal**, and technical support at **ESPOL**.

[Portfolio](https://andrsbv.github.io/andrsbv/) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

[![Security tools CI](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml/badge.svg)](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml)

---

**Pick an experiment:** [reveal one public key](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html) · [follow a PR title into a shell](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/index.html) · [inspect a server under pressure](https://github.com/andrsbv/boundary-http#reproduce-behavior-before-discussing-speed).

## Featured work

### PQ Readiness Radar · Bitcoin Key-Reveal Lab

**One public key. Multiple hidden links. An experiment you can reproduce.**

Which Bitcoin records become linkable if a public key is revealed? Change the assumption in a seven-record synthetic inventory and follow **0 → 2 → 3 new conditional links**. Exact bytes and derived encodings remain labeled; already-visible keys, preexisting links and unresolved script policies keep their original meaning.

| Built to answer | Working capability |
| :--- | :--- |
| Which records gain a link under this assumption? | Per-record transitions and per-candidate match counts |
| Did those bytes appear in the input or get derived? | Exact SEC matches and optional same-point encoding provenance |
| Can another maintainer reproduce the result? | Offline CLI, JSON/HTML reports and an opt-in new-link gate |
| Does the demo agree with the code? | 146 tests and 11 generated artifacts checked in CI |

[**Try the Key-Reveal Lab →**](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html) · [Exposure inventory](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/bitcoin-demo.html) · [Source-code demo](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html) · [Source & quick start](https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar)

Experimental community release, v0.3.0. Also includes conservative Python cryptography discovery and local script-commitment checks. No node access, fund movement or quantum-safety score; conditional links are not verified disclosures.

### Workflow Trust Auditor

**A pull-request title should stay data. Trace what happens when it becomes code.**

A value can cross four files before it reaches a shell. Workflow Trust Auditor follows that route through reusable workflows, nested local actions and environment bindings. Open the before/after case, inspect each hop, and see the targeted correction resolve its review candidate. Each call keeps its own inputs and evidence path.

| What it delivers | Why it matters |
| :--- | :--- |
| Workflow and composite-action provenance | Keep the original input visible across nested local calls |
| Permission ceilings and step ordering | Connect findings to the surrounding workflow configuration |
| JSON baselines and SARIF code flows | Review new findings and integrate evidence into development tools |
| 102 tests and a generated before/after casebook | Reproduce a targeted correction and verify the reports in CI |

[**Explore the before/after casebook →**](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/index.html) · [Full rule report](https://andrsbv.github.io/andrsbv/demos/workflow-trust-auditor.html) · [Source & quick start](https://github.com/andrsbv/workflow-trust-auditor) · [Analysis model](https://github.com/andrsbv/workflow-trust-auditor/blob/main/docs/analysis.md)

Experimental community release, v0.2.0. Static review candidates with explicit coverage limits; runtime exploitability is not established.

## Selected projects

| Project | Engineering focus | Evidence |
| :--- | :--- | :--- |
| [**Boundary HTTP**](https://github.com/andrsbv/boundary-http) | Make slow clients, full queues and late worker completions observable in a C++20/Linux server | 24 socket tests, 51 core checks and a reproducible loopback benchmark |
| [**Workflow Trust Auditor**](https://github.com/andrsbv/workflow-trust-auditor) | Trace untrusted inputs across workflows and nested local actions | 102 tests, a CI-verified before/after casebook and SARIF evidence paths |
| [**PQ Readiness Radar**](https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar) | Explore public-key disclosure assumptions alongside source cryptography and Bitcoin output evidence | 146 tests, a 0 → 2 → 3-link lab and exact/derived match provenance |

**Boundary HTTP** asks what happens after the happy path: clients trickle headers, queues fill, sockets disconnect and descriptors get reused. Change a bound, run the socket experiments and inspect the counters. It is an experimental Linux server for reproducible systems work.

[Server architecture](https://github.com/andrsbv/boundary-http/blob/main/docs/architecture.md) · [Verification record](https://github.com/andrsbv/boundary-http/blob/main/docs/verification.md) · [Protocol boundaries](https://github.com/andrsbv/boundary-http/blob/main/docs/scope.md)

<details>
<summary>Small utilities</summary>

[URL Triage](https://github.com/andrsbv/andrsbv/tree/main/projects/url-triage) is a small offline URL-inspection CLI: explicit indicators, redacted reports, JSON/CSV exports and 40 tests. It does not visit links or classify a URL as safe.

</details>

## Engineering interests

**Security & infrastructure:** cryptographic discovery, secure CI/CD, network isolation, IAM and operational risk.  
**Systems:** distributed services, failure recovery, Linux networking and concurrent servers.  
**Tools:** Python · Go · C++ · TypeScript · SQL · Linux · Docker · AWS · GitHub Actions.

At Banco Guayaquil, I worked on risk analysis, reporting automation and dashboards. At Solinal, I contributed React features, API integration and access controls. Those experiences shape the tools I want to build: useful, understandable and testable.

**Education:** B.S. Computer Science, ESPOL — expected May 2028.  
**Certifications:** CompTIA Security+ · Cisco CCNA: Introduction to Networks.  
**Languages:** Spanish · English.

## Build with me

I welcome reproducible bug reports, synthetic security fixtures, parser improvements and documentation contributions. Each security tool includes setup instructions, tests, an MIT license and a contribution guide.

[HTTP server roadmap](https://github.com/andrsbv/boundary-http/blob/main/ROADMAP.md) · [Workflow auditor roadmap](https://github.com/andrsbv/workflow-trust-auditor/blob/main/ROADMAP.md) · [PQC roadmap](https://github.com/andrsbv/andrsbv/blob/main/projects/pq-readiness-radar/ROADMAP.md) · [Open an issue](https://github.com/andrsbv/andrsbv/issues)

<sub>Useful software. Explicit trade-offs. Evidence over claims.</sub>
