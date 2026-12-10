# Andrés Bohórquez

### Security-minded engineering. Systems you can inspect.

Computer Science student at **ESPOL**, based in Guayaquil, Ecuador. I work across security, backend development and infrastructure, with experience in technology risk at **Banco Guayaquil**, software engineering at **Solinal**, and technical support at **ESPOL**.

[Portfolio](https://andrsbv.github.io/andrsbv/) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

[![Security tools CI](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml/badge.svg)](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml)

---

**Start with a reproducible case:** [one input, four files, one targeted correction](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/index.html). Compare the generated security evidence before and after the change.

## Featured work

### PQ Readiness Radar

**Inspect cryptographic evidence, from source code to Bitcoin outputs.**

Two offline views for security review: a cryptographic API inventory and **Bitcoin Exposure Lens**. The Bitcoin view links a key-hash output to exact public-key bytes visible in another supplied output, while keeping locally known scripts separate from evidence of public disclosure.

| What it delivers | Why it matters |
| :--- | :--- |
| Cross-output key-hash links | Follow a concrete relationship between supplied Bitcoin records |
| Verified local script commitments | Check the preimage without assuming it was revealed on-chain |
| Conservative Python scope resolution | Suppress known shadowing and reassignment false positives |
| 113 tests and two interactive demos | Reproduce findings, unknowns and privacy boundaries |

[**Explore Bitcoin Exposure Lens →**](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/bitcoin-demo.html) · [Source-code demo](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html) · [Source & quick start](https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar) · [Español](https://github.com/andrsbv/andrsbv/blob/main/projects/pq-readiness-radar/docs/README.es.md)

Experimental community release, v0.2.0. No node access, fund movement or quantum-safety score. Findings describe supplied evidence and require human review.

### Workflow Trust Auditor

**Follow untrusted data across GitHub Actions workflows, all the way to the script that uses it.**

An offline security analyzer for maintainers reviewing CI/CD changes. It traces selected event inputs through local reusable workflows, nested composite actions and environment bindings, preserving a separate evidence path for each call context.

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
| [**Boundary HTTP**](https://github.com/andrsbv/boundary-http) | C++20/Linux server: epoll, bounded workers, strict framing and descriptor-relative file access | 24 socket tests, 51 core checks and a reproducible loopback benchmark |
| [**Workflow Trust Auditor**](https://github.com/andrsbv/workflow-trust-auditor) | Trace untrusted inputs across workflows and nested local actions | 102 tests, a CI-verified before/after casebook and SARIF evidence paths |
| [**PQ Readiness Radar**](https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar) | Source cryptography inventory and offline Bitcoin output evidence | 113 tests, exact key-hash links and two interactive reports |

**Boundary HTTP** develops the C++ server direction of my systems portfolio. It makes overload, deadlines, socket ownership and shutdown behavior observable. Its scope is deliberately narrow: an experimental Linux server for learning and reproducible engineering work.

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
