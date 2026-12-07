# Changelog

## 0.2.0 — 2026-12-06

- Add Bitcoin Exposure Lens: offline output-template recognition, exact cross-output key-hash links and local script commitment verification. Distinguish local knowledge from publicly visible output evidence.
- Add private-by-default text/JSON/HTML reports, a synthetic Bitcoin demo, bounded JSON loading, explicit incomplete-coverage status and an opt-in public-key review gate.
- Resolve Python imports conservatively per lexical scope; suppress shadowed, reassigned and conditional bindings. Keep the existing source JSON schema and rule IDs.
- Create report files with owner-only permissions on POSIX, reject non-regular outputs, and prevent Bitcoin input from being overwritten by a report.
- Expand the regression suite from 43 to 113 tests. Document reduced recall, unsupported script/history analysis and remaining dynamic-resolution limits.

This remains experimental review software, without an independent security audit or wallet-safety certification.

## 0.1.0 — 2026-12-03

Initial working release with offline analysis, machine-readable output, deterministic synthetic examples, tests, MIT license and contribution guidance. Coverage limitations are documented in the README. This is an early community release, not an audited security product.
