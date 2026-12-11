# Changelog

## Browser update — 2026-12-11

- Add a local public-key and output-script calculator, an interactive match diagram, hash inspection and redacted JSON export.
- Compare the browser engine with the Python model and check the calculator and standalone reports at three viewport widths.
- Simplify the source, inventory and scenario reports for focused review.

## 0.3.0 — 2026-12-11

- Add Bitcoin Key-Reveal Lab: an offline counterfactual disclosure command with explicit scenario provenance and an unchanged inventory baseline.
- Match exact SEC public-key hashes, optionally derive the other encoding of the same curve point, and label the two match types separately.
- Add per-candidate impact counts, per-record transitions, private text/JSON/HTML reports and an opt-in new-link gate.
- Bound public-key inputs and protect both source files from report overwrite.
- Add 33 regression tests (146 total) and a generated interactive 0 → 2 → 3-link lab. CI verifies all 11 public demo artifacts and scenario gates.

Existing source and Bitcoin inventory schemas remain unchanged; scenarios use a separate report type. These are conditional links within a supplied inventory, not verified public disclosures, funds at risk or wallet-safety verdicts.

## 0.2.0 — 2026-12-06

- Add Bitcoin Exposure Lens: offline output-template recognition, exact cross-output key-hash links and local script commitment verification. Distinguish local knowledge from publicly visible output evidence.
- Add private-by-default text/JSON/HTML reports, a synthetic Bitcoin demo, bounded JSON loading, explicit incomplete-coverage status and an opt-in public-key review gate.
- Resolve Python imports conservatively per lexical scope; suppress shadowed, reassigned and conditional bindings. Keep the existing source JSON schema and rule IDs.
- Create report files with owner-only permissions on POSIX, reject non-regular outputs, and prevent Bitcoin input from being overwritten by a report.
- Expand the regression suite from 43 to 113 tests. Document reduced recall, unsupported script/history analysis and remaining dynamic-resolution limits.

This remains experimental review software, without an independent security audit or wallet-safety certification.

## 0.1.0 — 2026-12-03

Initial working release with offline analysis, machine-readable output, deterministic synthetic examples, tests, MIT license and contribution guidance. Coverage limitations are documented in the README. This is an early community release, not an audited security product.
