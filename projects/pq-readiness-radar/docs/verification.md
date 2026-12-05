# Verification record

Date: 2026-12-03. This record describes observed checks, not a general security guarantee.

- Python 3.12.16: 43 unit tests passed.
- Demo scan: 3 source files, 10 findings: 5 migration candidates, 3 context-review candidates and 2 PQC-integration candidates.
- Wheel built without runtime dependencies, installed into a clean virtual environment, and both version and scan commands executed successfully outside the source directory.
- JSON and HTML reports generated from the synthetic example project. HTML escaping, control-character visibility, SARIF locations and CLI behavior are covered by tests.
- On December 4, 2026, the published HTML demo was reviewed in Chromium: layout, rule search, category filtering, combined empty results, evidence expansion and reset to all ten findings. This is not cross-browser or mobile accessibility certification.
- GitHub Actions passed all eight package/version jobs on Python 3.11–3.14 for commit `9bb08c9`: [CI run](https://github.com/andrsbv/andrsbv/actions/runs/47439005379).

The project has not received an independent cryptographic or security audit. It detects source candidates and does not implement cryptography.
