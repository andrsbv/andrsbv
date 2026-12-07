# Bitcoin Exposure Lens: evidence model

Version 0.2.0 inspects a **supplied JSON array**, compatible with the output of Bitcoin Core's [`listunspent`](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/listunspent/). It does not establish that a transaction exists, remains unspent, belongs to anyone, or is spendable. It never connects to a node. Counts describe input records, not verified holdings.

## Input and bounds

Each record requires a nonempty, even-length hexadecimal `scriptPubKey`. Optional `redeemScript` and `witnessScript` must match the appropriate outer commitment. `reused`, if supplied, must be Boolean. `txid` and `vout` may both be omitted for minimal fixtures; if either is present, both must be valid (64 hex digits and a uint32 integer). All occurrences of a duplicate outpoint are excluded as invalid, avoiding an arbitrary first-wins result.

Other Bitcoin Core fields are ignored, including `address`, `amount`, `label`, `desc`, `parent_descs`, `safe` and confirmation metadata. The export's coverage depends on the RPC filters, wallet state and wallet knowledge. It is not a transaction-history inventory.

| Bound | Behavior |
| --- | --- |
| 2,000,000 input bytes | Reject larger exports before JSON parsing |
| 2,000 array records | Reject larger arrays |
| 10,000 bytes per script | Reject invalid or oversized script fields |
| 8 source links per result | Retain the full count in `matching_output_count` |

Only regular files are accepted. Symbolic links and special files, including FIFOs, are rejected. Duplicate JSON object keys, non-finite numbers, malformed UTF-8 and excessive parser nesting are rejected. These are bounded local inputs, not a hostile multi-tenant service isolation boundary. On systems supporting `O_NOFOLLOW`, last-component checks reduce symlink races; parent-directory races are outside the threat model.

RIPEMD-160 must be available in the Python/OpenSSL build. Unsupported builds fail explicitly instead of silently omitting key links. There are no third-party runtime dependencies.

## Classification and linking

| Template | Initial assessment | Index contribution |
| --- | --- | --- |
| P2PK, canonical bare multisig | `key_visible` | Exact compressed/uncompressed SEC key bytes |
| P2TR (v1, 32-byte output key) | `key_visible` | None: no alternate encodings are derived |
| P2PKH, P2WPKH | `commitment_only` | Query the visible-key HASH160 index |
| P2SH, P2WSH | `script_policy_unknown` | None, including locally provided preimages |
| Starts with OP_RETURN | `unspendable_template` | None, even if bytes resemble a key |
| Other scripts or future witness versions | `unsupported` | None |

For a P2PKH/P2WPKH record, an exact key-hash match changes the assessment to `key_linked` and adds references such as `output-0001`. The tool checks that supported SEC and x-only key encodings describe secp256k1 points. Bare multisig recognition requires direct 33/65-byte key pushes, consistent key counts and a valid threshold. It does not interpret arbitrary Script, prove signature validity, determine which keys are owned or validate transactions against consensus.

`invalid` describes input/recognition validation failures, **not a general claim that an output cannot exist on-chain**. A script with an unusable point encoding can exist in a transaction. The tool excludes such records from its index and makes the coverage gap explicit.

An unmatched hash can have a public key disclosed in a prior spend, another output not included here, an alternate encoding or another public source. A report without `key_linked` findings is not proof of no key reuse. Taproot script-path policies, annexes, control blocks and historical witnesses are not analyzed.

## Local script knowledge versus public evidence

For P2SH, `HASH160(redeemScript)` must match the output commitment. For P2WSH, `SHA256(witnessScript)` must match. Nested P2SH-P2WSH is supported only after validating the redeem script. A preimage attached to an incompatible template, or a mismatched commitment, makes the record invalid.

The report records the verified field and recognized inner template. It intentionally does **not** add local preimage keys to the public index: the presence of a script in a wallet export does not establish prior on-chain disclosure. Wrapped P2WPKH hashes are not included in cross-output linking in this version. An unknown inner template remains unresolved even when its hash matches.

Bitcoin Core's `safe` field concerns the node's spending policy; it is not a quantum-security assessment. `reused` is reported as export metadata, not independently verified history. Both distinctions are documented in the [RPC reference](https://bitcoincore.org/en/doc/30.0.0/rpc/wallet/listunspent/).

## Output and privacy

The Bitcoin JSON report uses `schema_version: 1` and `report_type: "bitcoin_exposure"`. Records include an input index, template, assessment, evidence, local commitment checks, source-record links and follow-up questions. The existing source report's schema and rule IDs are unchanged. Bitcoin reports do not use SARIF because their locations are inventory records, not source-code findings.

Reports omit addresses, transaction IDs, amounts, labels, descriptors, scripts, key bytes and input paths. Input order, template counts, reuse flags and relationships remain visible. This minimizes disclosure; it does not guarantee anonymity. Keep original exports private and inspect reports before sharing. The hosted examples contain synthetic data only.

Recognized seed/private-key field names cause rejection of that record, but this is not a comprehensive secret detector. Never supply seeds, private keys or wallet backups. Unknown input values are neither reflected in diagnostics nor exported. HTML escapes displayed data, has no external assets, and restricts its inline filtering script with a CSP hash. Reference links contact their destination only when clicked.

## Exit behavior

- `0`: all supplied records handled within the supported scope, including an empty array.
- `1`: `--fail-on-public-key` explicitly enabled and a visible or linked key found.
- `2`: input/output failure or any unsupported/invalid record, even when the review gate would also trigger. A record-level coverage failure still produces a report; a malformed file may prevent one.

These are processing/review statuses, not wallet-security verdicts. No recommended transfers, attack deadlines, amounts at risk or “quantum-proof” percentages are calculated.

Primary specifications: [P2SH / BIP 16](https://github.com/bitcoin/bips/blob/master/bip-0016.mediawiki), [SegWit / BIP 141](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki), [Schnorr / BIP 340](https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki), [Taproot / BIP 341](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki).
