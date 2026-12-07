# Verification record

Date: **2026-12-06**. These are observed checks, not a security guarantee or a measured precision/recall benchmark.

## Version 0.2.0

- Python 3.12.16 on Linux: **113 unit tests passed**; package compilation passed.
- Breakdown: 43 existing source/report checks, 28 Python lexical-resolution checks and 42 Bitcoin evidence/input/CLI checks.
- Bitcoin cases include an independent known HASH160 vector, exact serialized-key links, Taproot index exclusion, local-versus-public script knowledge, nested commitments, invalid points, duplicate outpoints, malformed JSON, bounds, FIFOs/symlinks, restrictive report creation, privacy, CSP and review-gate precedence.
- Source demo: 3 files and 10 findings (5 migration candidates, 3 context-review candidates and 2 PQC-integration candidates).
- Bitcoin demo: 8 synthetic records; 2 visible, 1 linked, 1 hash-only, 2 script-policy reviews, 1 unsupported, 1 OP_RETURN, 0 invalid. The deliberate unsupported record makes coverage incomplete and the CLI exits `2` after generating the report.
- A wheel was built without runtime dependencies, installed with `--no-index --no-deps` into a fresh virtual environment, and invoked **outside the source directory**. Version, source scan and Bitcoin JSON commands returned the expected outputs/statuses.
- Both checked-in HTML/JSON demo pairs were regenerated from their documented synthetic fixtures.

## Published verification

- Commit [`9268601`](https://github.com/andrsbv/andrsbv/commit/9268601042b2fb33955c130f31dfd0b4688c3b80): all eight package/version jobs passed in [Security tools CI](https://github.com/andrsbv/andrsbv/actions/runs/47737583712). PQ Readiness Radar passed its suite, compilation and installed-command check on Python **3.11, 3.12, 3.13 and 3.14**; the existing URL Triage matrix also passed.
- [GitHub Pages deployment](https://github.com/andrsbv/andrsbv/actions/runs/47737583011) succeeded for that commit.
- The published Bitcoin demo was exercised in Chromium: eight initial records; category filtering to one linked-key record; following its source link restored hidden records; searching for `output-0006` showed its verified local witness commitment; combined filters produced an explicit empty state; reset restored all eight records.
- The deployed portfolio was visually inspected with the new PQ Readiness Radar feature first, version 0.2.0, 113-test count and links to both demos. The Bitcoin report's desktop layout was also visually checked. These are specific browser observations, not cross-browser or mobile accessibility certification.

## Earlier observed checks

The 0.1.0 source demo was reviewed in Chromium on December 4, 2026: layout, rule search, category filtering, empty results and evidence expansion. All eight package/version jobs passed for commit `9bb08c9`: [CI run](https://github.com/andrsbv/andrsbv/actions/runs/47439005379). These observations apply to that earlier revision, not automatically to the new Bitcoin module.

No independent cryptographic/security audit, real-wallet evaluation, blockchain synchronization or cross-browser accessibility certification has been performed. No live user wallet data is needed by the regression suite.
