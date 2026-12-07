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

The repository CI matrix targets Python 3.11–3.14 on Ubuntu. A configuration is not a result: remote CI and browser observations for this revision are recorded separately below once completed.

## Earlier observed checks

The 0.1.0 source demo was reviewed in Chromium on December 4, 2026: layout, rule search, category filtering, empty results and evidence expansion. All eight package/version jobs passed for commit `9bb08c9`: [CI run](https://github.com/andrsbv/andrsbv/actions/runs/47439005379). These observations apply to that earlier revision, not automatically to the new Bitcoin module.

No independent cryptographic/security audit, real-wallet evaluation, blockchain synchronization or cross-browser accessibility certification has been performed. No live user wallet data is needed by the regression suite.
