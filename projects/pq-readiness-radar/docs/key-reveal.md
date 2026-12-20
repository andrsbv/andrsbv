# Bitcoin Key-Reveal Lab

## Reading the bit matrix

[Inspect byte 3 of output 03](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html?byte=3). Each of the 20 columns shows eight bits from high to low. Dark marks are ones. Orange marks a difference from the output. The full row for the supplied 33-byte encoding differs in **79 of 160 bits**. The 65-byte encoding matches all 160. These distances describe the example hashes only. They say nothing about the difficulty of recovering a key.

Select a column, move the slider with the arrow keys, or jump to the first byte with the most differences. The numbered byte runs from 1 to 20. The script offset starts at 0 and includes the opcodes that precede the hash. The optional `byte` parameter selects only the bundled example. The page never serializes edited inputs into a link.

## Inspect a public script

In the browser, select output **03** and choose a byte under **Inside the output script**. The linked HASH160 chart follows the selection. Arrow keys, Home and End move the cursor. Offsets start at zero in the output script, and hash bytes are numbered 1 through 20. Compare outputs **01** and **02**. The same public-key hash starts at offsets 2 and 3 respectively.

Only P2PKH and P2WPKH expose a direct public-key hash in this view. The field layout distinguishes script commitments, SEC keys, x-only keys and multisignature fields. Unknown templates, invalid points and arbitrary OP_RETURN data remain hidden. The layout reads public bytes locally without executing scripts, validating transactions or changing the redacted JSON schema.

[Bitcoin developer guide](https://developer.bitcoin.org/devguide/transactions.html) · [Witness programs](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki) · [Taproot outputs](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki)

**One public key can connect several apparently separate key-hash records. Explore that dependency before making claims about a wallet.**

The `bitcoin-scenario` command adds a counterfactual view to the existing exposure inventory. It answers: *if these public SEC keys were disclosed, which supported records would gain a key-hash link under the selected matching model?* It does not assert that disclosure actually occurred.

[Open the interactive lab](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html) · [Synthetic input](../examples/key-reveal) · [Existing inventory model](bitcoin-exposure.md)

## Reproduce the lab

From the project directory, with Python 3.11+:

```bash
python -m pqradar bitcoin-scenario examples/key-reveal/inventory.json \
  --public-keys examples/key-reveal/public-keys.json \
  --format html --output exact-scenario.html

python -m pqradar bitcoin-scenario examples/key-reveal/inventory.json \
  --public-keys examples/key-reveal/public-keys.json \
  --include-equivalent-encodings \
  --format html --output equivalent-scenario.html
```

The first report has **two newly linkable records**. The second has **three**, with the additional match explicitly labeled `equivalent_sec`. The baseline in both remains identical: two visible-key records, one already-linked record, three key-hash-only records and one unresolved script-policy record. None of these numbers represents a balance.

Generate the complete public lab and all demo reports with `python scripts/build_demos.py`. CI runs the same generator with `--check` and fails if committed output drifts from the analyzer or fixtures. The public lab embeds the synthetic inputs and calculates the comparison inside the browser. The linked Python reports provide a separate reference for that example.

## Use the browser calculator

Select **Edit inputs**, supply one public SEC key and paste one public `scriptPubKey` hex string per line. **Calculate links** updates the graph and ledger. Select an output for the two hash comparisons, or inspect a previously visible source record. The graph groups outputs into pages of seven. **Clear all** removes the inputs and current result from the page. **Restore example** loads the synthetic fixture.

The editor accepts 1–64 scripts, at most 10,000 bytes each and 65,536 characters overall. Keep wallet exports, credentials and private keys out of the editor. It accepts raw public scripts only. Use the CLI for multiple candidate keys, outpoint validation, duplicates and local script commitments. Every input row is counted separately in the browser. Incomplete coverage is reported for unsupported templates and invalid public points. A malformed hex line stops the comparison.

The page uses Web Crypto SHA-256 and a fixed 32-byte RIPEMD-160 adapter from [hash.js 1.1.7](https://github.com/indutny/hash.js) with its MIT notice included. The script runs locally with no fetches, analytics or persistent page storage. Browser output `key_reveal_browser_review` omits scripts, keys and hashes. It includes row numbers and source relationships, so review the export before sharing. The inspector displays hashes on screen.

Run `python scripts/check_browser_lab.py` with Node 20+ for automated comparisons against Python. The tests cover exact and equivalent encodings, the negative point, baseline links, invalid inputs, redaction and the 64-row limit. Browser checks in `scripts/browser_smoke.py` use a local copy of the generated page.

## Two CLI inputs, two kinds of evidence

| Input | Meaning |
| --- | --- |
| Inventory JSON | The same bounded, `listunspent`-shaped array accepted by `bitcoin`; supplied output evidence, not authenticated blockchain data |
| Public-key JSON | An array of at most 64 hex-encoded SEC public keys, explicitly treated as disclosure assumptions |

Keys must be valid compressed (33-byte) or uncompressed (65-byte) secp256k1 public-point encodings. X-only keys, addresses, extended keys, private keys and objects are rejected. An invalid candidate rejects the whole scenario; it is not silently skipped. Empty arrays are allowed for a baseline-only run. Duplicate byte encodings are grouped, preserving the contributing local input indexes.

Only regular input files are accepted. The inventory limit is 2,000,000 bytes / 2,000 records; the key-file limit is 16,384 bytes / 64 entries. The existing UTF-8, JSON, symlink, special-file and duplicate-outpoint checks apply. Both input files are protected from report overwrite, including hardlink aliases.

## Matching and provenance

1. Run the existing inventory analyzer without injecting scenario keys. Preserve its assessments, source links and coverage status.
2. Build a separate index of `HASH160` values for the assumed public keys.
3. With `--include-equivalent-encodings`, derive the other SEC encoding of **the same curve point** and index it with distinct provenance. This is public-point serialization, not private-key derivation. The negative point is not inferred.
4. Match only the direct P2PKH/P2WPKH key hashes of validated inventory records.
5. Mark a record `new_key_link` only when its baseline was `commitment_only` and a candidate matches. A preexisting `key_linked` record can match a candidate without being counted as new. Invalid, unsupported and script-policy-unknown records stay `unresolved`.

Each match names its local candidate ID and either `exact_sec` or `equivalent_sec`. At most eight candidate links are displayed per record; full candidate counts and per-candidate totals remain available. If both encodings of the same point are explicitly supplied, they remain separate candidates; a matched output is still counted once. Candidate IDs and record IDs are positional within this analysis, not stable identities for comparing different exports.

The ordinary `bitcoin` baseline still uses exact visible SEC bytes from supported P2PK/bare-multisig outputs. Enabling equivalent encodings changes only the explicit scenario, not the baseline algorithm or historical evidence. A baseline link can be missing because of the narrower model; "new" means newly found relative to that model, not newly exposed in time.

Wrapped policies, historical transaction witnesses and Taproot key derivation are not analyzed. Local redeem/witness scripts do not become public just because they are present. A hash match is not a signature check, consensus validation or proof of relay acceptance; uncompressed SegWit keys have policy restrictions described in [BIP 141](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki#new-script-semantics). [BIP 16](https://github.com/bitcoin/bips/blob/master/bip-0016.mediawiki) explains why a script hash is a different commitment from a direct public-key hash.

## Output and automation

Text, JSON and self-contained HTML are supported. JSON uses `report_type: "bitcoin_key_reveal_scenario"` and `schema_version: 1`. It includes the unchanged baseline summary, assumptions, per-record transitions, candidate counts and explicit coverage gaps. HTML supports filtering by change and searching record/candidate IDs.

```bash
python -m pqradar bitcoin-scenario local-inventory.json \
  --public-keys local-public-keys.json --fail-on-new-link
```

| Exit | Meaning |
| --- | --- |
| `0` | Completed within supported scope; the optional new-link gate did not trigger |
| `1` | `--fail-on-new-link` was requested and at least one record gained a conditional link |
| `2` | Invalid file/output operation or incomplete inventory coverage; takes precedence over the gate |

Reports omit key bytes, scripts, addresses, transaction IDs, amounts, labels, descriptors and input paths. Relationships and local array positions remain visible; reports are not guaranteed anonymous. Output creation uses the existing owner-only permissions and explicit overwrite rules.

This is a tool for review, research and education. It does not predict a quantum-computer arrival date, certify post-quantum security, recommend moving funds, or establish that any supplied output exists or remains unspent.
