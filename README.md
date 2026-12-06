# Andrés Bohórquez

### Security-minded engineering. Systems you can inspect.

Computer Science student at **ESPOL**, based in Guayaquil, Ecuador. I work across security, backend development and infrastructure, with experience in technology risk at **Banco Guayaquil**, software engineering at **Solinal**, and technical support at **ESPOL**.

[Portfolio](https://andrsbv.github.io/andrsbv/) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

[![Security tools CI](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml/badge.svg)](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml)

---

## Featured work

### Workflow Trust Auditor

**Follow untrusted data across GitHub Actions workflows, all the way to the script that uses it.**

An offline security analyzer for maintainers reviewing CI/CD changes. It traces selected event inputs through local reusable workflows and environment bindings, with an evidence path for each finding.

| What it delivers | Why it matters |
| :--- | :--- |
| Multi-file input provenance | Review the source, call chain and downstream script together |
| Permission ceilings and step ordering | Connect findings to the surrounding workflow configuration |
| JSON baselines and SARIF code flows | Review new findings and integrate evidence into development tools |
| 54 tests and paired examples | Check risky patterns against their corrected counterparts |

[**Explore the live report →**](https://andrsbv.github.io/andrsbv/demos/workflow-trust-auditor.html) · [Source & quick start](https://github.com/andrsbv/workflow-trust-auditor) · [Analysis model](https://github.com/andrsbv/workflow-trust-auditor/blob/main/docs/analysis.md)

Early community release, v0.1.0. Static review candidates with explicit coverage limits; runtime exploitability is not established.

### PQ Readiness Radar

**Make the first step of a post-quantum migration concrete: find the cryptography.**

An offline scanner that finds cryptographic API-call candidates in Python and JavaScript/TypeScript, connects them to file-and-line evidence, and produces an inventory for engineering review.

| What it delivers | Why it matters |
| :--- | :--- |
| RSA, ECC and DH discovery | Locate migration candidates and identify their purpose |
| Separate AES, hash and PQC review categories | Keep distinct security questions separate |
| Searchable HTML, JSON and SARIF | Share findings with people and development tools |
| 43 tests and documented detection limits | Make results reproducible and open to scrutiny |

[**Explore the live demo →**](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html) · [Source & quick start](https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar) · [Español](https://github.com/andrsbv/andrsbv/blob/main/projects/pq-readiness-radar/docs/README.es.md)

Early community release, v0.1.0. Findings require human review; this is a discovery tool, not a security certification.

## Selected projects

| Project | Engineering focus | Evidence |
| :--- | :--- | :--- |
| [**Boundary HTTP**](https://github.com/andrsbv/boundary-http) | C++20/Linux server: epoll, bounded workers, strict framing and descriptor-relative file access | 24 socket tests, 51 core checks and a reproducible loopback benchmark |
| [**Workflow Trust Auditor**](https://github.com/andrsbv/workflow-trust-auditor) | Trace untrusted inputs across GitHub Actions workflows | 54 tests, paired fixtures and SARIF evidence paths |
| [**PQ Readiness Radar**](https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar) | Inventory cryptographic API calls for post-quantum migration review | 43 tests, file-and-line evidence and an interactive report |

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
