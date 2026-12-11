# Community roadmap

Shipped capabilities and proposed work are separate. No delivery dates are promised.

## Shipped in 0.3.0

- Key-Reveal Lab: explicit public-key disclosure scenarios with preserved baselines.
- Exact and optional equivalent-SEC matching, per-candidate counts and an opt-in new-link gate.
- A reproducible interactive lab and CI checks for all generated demos.
- 144 tests, including 31 scenario, privacy, filesystem, rendering and gate regressions.

## Shipped in 0.2.0

- Conservative lexical Python import resolution, with paired scope/shadowing regression tests.
- Bitcoin Exposure Lens: canonical output templates, exact visible SEC-key/hash links and verified local script commitments.
- Bitcoin text/JSON/HTML reports with minimized identifiers, explicit unknowns, synthetic fixtures and an opt-in review gate.
- Bounded JSON inputs, duplicate-outpoint handling and safer report-file creation.
- 113 tests across source detection, Bitcoin evidence, reports and CLI behavior.

## Shipped in 0.1.0

- Python AST candidates and literal JS/TS API candidates; eleven stable review rules.
- Source HTML, JSON, text and SARIF reports, with purpose-aware guidance and primary references.
- Bounded, offline source scans, visible coverage failures, synthetic demos and contribution guidance.

## Small first contributions

1. **Regression fixtures:** reproduce a missed or false source candidate, or an unsupported output template. Include the expected interpretation and a negative case.
2. **Privacy review:** check that identifiers and original values cannot leak through errors or reports. Use synthetic values only.
3. **Accessibility review:** test keyboard navigation, long content, high contrast and print behavior. Include the browser/version and a reproducible case.
4. **Spanish display text:** translate report labels without changing machine IDs or JSON meaning.

## Larger proposals

| Proposal | Acceptance criteria |
| --- | --- |
| Real JS/TS parser | Resolve supported imports/aliases, exclude regex literals, benchmark parsing and disclose added dependencies. |
| Local historical Bitcoin evidence | Accept a specified offline transaction/witness format; validate provenance and commitments; distinguish unverified exports from chain-validated data. No automatic network queries. |
| More Bitcoin script policies | Define exact supported templates and wrapped-key behavior; preserve public-versus-local evidence; include primary vectors and negative cases. No general safety score. |
| Certificate inventory | Public certificates only; separate key type from signature algorithm; no private keys or required network access. |
| Dependency and CBOM adapter | Choose a released schema, validate output and distinguish declared, detected and unknown uses. |
| Inventory comparison | Stable identities and visible coverage differences. Bitcoin record indexes are currently positional, not cross-export identities. |

Discuss substantial designs in an issue first. No custom signing/PQC primitives, wallet transfers or speculative quantum timelines are planned. None of these proposals is an existing feature.
