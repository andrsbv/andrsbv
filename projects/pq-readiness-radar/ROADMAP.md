# Community roadmap

This file separates shipped capabilities from proposed work. It is not a promise of delivery dates.

## Shipped in 0.1.0

- Python AST candidates and literal JS/TS API candidates.
- Eleven review rules with purpose-aware guidance and primary references.
- HTML, JSON, text and SARIF reports; a synthetic demo.
- Bounded, offline, read-only scans with visible coverage failures.
- Tests, contribution instructions and issue templates.

## Small first contributions

1. **Regression fixtures:** add a minimal, synthetic false-positive or missed-call example. Include expected scope and a test before changing a detector.
2. **Spanish rule translations:** preserve machine IDs and English API names; offer a display-language option without changing JSON meaning.
3. **Accessibility review:** test keyboard navigation, high contrast, long paths and print layout. Include browser/version and a reproducible case.

## Larger proposals

| Proposal | Acceptance criteria |
| --- | --- |
| Scope-aware Python resolution | Track shadowing and reassignments; add positive and negative fixtures; document remaining dataflow limits. |
| Real JS/TS parser | Resolve supported imports and aliases; exclude regex literals; benchmark parsing and disclose the added dependency. |
| Certificate inventory | Public certificates only; separate key type from signature algorithm; never require private keys or network access. |
| Dependency and CBOM adapter | Choose a specific released schema, validate generated files and clearly distinguish declared, detected and unknown uses. |
| Inventory comparison | Stable finding identities, added/removed candidates and visible baseline coverage differences. |

Discuss a substantial design in an issue before implementing it. No custom crypto, wallet transfers or speculative quantum timelines are planned.

