# Contributing

Small, reproducible improvements are welcome. The most useful contribution is a detector example with an expected result and an explanation of why it matters.

1. Fork and create a focused branch.
2. Run `python -m unittest discover -s tests -v` using Python 3.11+.
3. Add a synthetic fixture and a test for a behavioral change. Include a negative example for new detection rules. For Bitcoin fixtures, specify whether evidence is visible in the output or supplied only as a local script preimage. Add independent expected hashes/encodings where possible; never derive every expected result using the function under test.
4. Update detection documentation and primary references when scope changes. Scenario tests must distinguish assumed disclosures from observed evidence and include exact/derived negative cases.
5. Regenerate synthetic demos with `python scripts/build_demos.py`, then verify `python scripts/build_demos.py --check`.
6. Open a pull request describing the problem, result, verification and remaining limitations.

Never include real keys, credentials, employer code, customer identifiers, wallet seeds, real wallet exports or live incident data. Do not make network requests or execute target code from detectors. Do not call a finding a confirmed vulnerability or a system quantum-proof. Stable rule IDs and JSON schema changes need explicit compatibility consideration.

For ordinary bugs use the issue form. For security-sensitive reports read [SECURITY.md](SECURITY.md). Be respectful, credit contributors and keep technical disagreements focused on evidence. Contributions are made under this repository's MIT license.

