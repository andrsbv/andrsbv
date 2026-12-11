# Synthetic Key-Reveal Lab

These seven fabricated records use two public secp256k1 test points, G and a second point B. **They are not holdings, wallet exports or payment destinations.** No funds should be sent to scripts derived from these public test points.

`public-keys.json` contains the compressed SEC encoding of G. `no-additional-keys.json` is the empty assumption used for the initial view.

| Record | Inventory baseline | Exact key assumption | Same point, both encodings |
| --- | --- | --- | --- |
| 0001 · P2WPKH(G compressed) | Key hash only | New exact link | New exact link |
| 0002 · P2PKH(G compressed) | Key hash only | New exact link | New exact link |
| 0003 · P2PKH(G uncompressed) | Key hash only | No new link | New equivalent-encoding link |
| 0004 · P2TR(B x-coordinate) | Visible output key | Unchanged | Unchanged |
| 0005 · P2WSH(local multisig G) | Script policy unresolved | Unresolved | Unresolved |
| 0006 · P2PK(B compressed) | Visible key | Unchanged | Unchanged |
| 0007 · P2WPKH(B compressed) | Linked to record 0006 | Already linked | Already linked |

The total new links are **0 → 2 → 3**. The already-visible point B is different from the assumed point G: preexisting links must not inflate the new-link count. Unit tests separately verify that switching encodings never substitutes the negative point. The local witness script is a commitment check, not evidence of public disclosure.

Reproduction commands and interpretation limits are in [the model](../../docs/key-reveal.md). `python scripts/build_demos.py --check` verifies that the published demo artifacts agree with these inputs and the real analyzer.
