# Synthetic Bitcoin evidence fixture

`demo-utxos.json` is a minimal, fabricated `listunspent`-shaped array. It is **not a wallet export or proof of holdings**. It contains no addresses, amounts, transaction IDs or private keys. Its public point is the well-known secp256k1 generator; scripts built from it must never be used for payments.

| Record | Template | Expected result |
| --- | --- | --- |
| output-0001 | P2PK, compressed generator point | Key visible; feeds the exact SEC/HASH160 index |
| output-0002 | P2WPKH, hash of that exact key | Key linked to output-0001; `reused` is only reported metadata |
| output-0003 | P2TR, generator x-coordinate | Key visible; does not feed the SEC index |
| output-0004 | P2PKH, unrelated synthetic hash | Key hash only in this inventory; not a safety claim |
| output-0005 | P2SH-P2WPKH with a local redeem script | Verified local commitment; script policy still needs review |
| output-0006 | P2WSH with local 1-of-1 multisig script | Verified local commitment; local key does not enter the public index |
| output-0007 | Future witness version 2 | Unsupported; incomplete coverage and exit `2` |
| output-0008 | OP_RETURN with the bytes `demo` | Outside signing-key inventory |

The expected summary is 2 visible, 1 linked, 1 hash-only, 2 script-policy reviews, 1 unsupported, 1 OP_RETURN and 0 invalid. There is one reported reuse flag. These are record counts, not balances or security scores.

```bash
python -m pqradar bitcoin examples/bitcoin/demo-utxos.json --format html --output bitcoin-report.html
```

The report is written **before** the deliberate incomplete-coverage exit `2`. The checked-in [HTML](../../docs/bitcoin-demo.html) and [JSON](../../docs/bitcoin-demo.json) were generated from this array. Filters, record links and local-commitment details can all be exercised without real wallet data.
