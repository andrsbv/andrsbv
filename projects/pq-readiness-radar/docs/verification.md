# Verification record

Date: 2026-12-03. This record describes observed checks, not a general security guarantee.

- Python 3.12.16: 43 unit tests passed.
- Demo scan: 3 source files, 10 findings: 5 migration candidates, 3 context-review candidates and 2 PQC-integration candidates.
- Wheel built without runtime dependencies, installed into a clean virtual environment, and both version and scan commands executed successfully outside the source directory.
- JSON and HTML reports generated from the synthetic example project. HTML escaping, control-character visibility, SARIF locations and CLI behavior are covered by tests.
- Browser rendering and interactive visual checks were not completed in this environment. The HTML demo is available for manual review; do not interpret this record as cross-browser UI validation.
- GitHub Actions is configured at the repository root for Python 3.11–3.14. Remote CI results are separate from these local checks and should be read from the Actions tab.

The project has not received an independent cryptographic or security audit. It detects source candidates and does not implement cryptography.
