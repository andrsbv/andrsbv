# PQ Readiness Radar

**Check a Bitcoin output against a public key, directly in your browser.**

PQ Readiness Radar turns cryptographic review into an experiment you can inspect. Its **Bitcoin Key-Reveal Lab** compares an output inventory with a disclosure assumption, traces exact and equivalent-encoding matches, and keeps the original evidence intact. Its source scanner maps supported cryptographic API calls to concrete migration-review questions.

Built for security engineers, wallet researchers and open-source maintainers who need a reproducible explanation behind a result.

Python 3.11+ · Zero runtime dependencies · MIT · Experimental release: **0.3.0**

[**Try the Key-Reveal Lab →**](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html) · [Exposure inventory](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/bitcoin-demo.html) · [Source-code demo](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html) · [Español](docs/README.es.md)

[**Inspect the bytes of output 03**](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html). Select a byte in the script. The eight positions underneath the hash tracks show which bits differ for the selected encodings. Only a complete 20-byte match counts. The example is synthetic and runs offline.

## Try the sample

Open the lab and select **output 03**. Its hash misses the supplied bytes but matches the other encoding of the same point. Select a byte in **Inside the output script** to trace its position in the output. Move the byte slider to compare the 20 positions of each HASH160 digest. Toggle the three modes to see **0 → 2 → 3 new links** in the seven-record example.

- **Explain the connection:** every conditional match identifies the candidate and whether the bytes were supplied or derived.
- **Keep the baseline intact:** already-visible keys and preexisting links do not inflate the new-link count. Unknown script policies stay visible.
- **Take it into your workflow:** local CLI, text/JSON/HTML reports and an opt-in gate for new conditional links.
- **Reproduce the public demo:** CI checks all 11 generated artifacts against the actual analyzer and synthetic fixtures.

```bash
python -m pqradar bitcoin-scenario examples/key-reveal/inventory.json \
  --public-keys examples/key-reveal/public-keys.json \
  --include-equivalent-encodings --format html --output scenario.html
```

Run from this project directory. The generated report has three newly linkable records in this fixture. [Read the scenario model](docs/key-reveal.md) for the exact assumptions and input format. The browser computes the comparison locally. Select **Edit inputs** to try one public SEC key and up to 64 public output scripts. Pick an output to inspect the matching hashes, then export a JSON review without raw scripts, keys or hashes. The Python command accepts larger, structured inventories. Neither mode connects to a wallet.

## Get started

```bash
git clone https://github.com/andrsbv/andrsbv.git
cd andrsbv/projects/pq-readiness-radar
python -m pqradar scan examples/demo-project --format html --output source-report.html
python -m pqradar bitcoin examples/bitcoin/demo-utxos.json --format html --output bitcoin-report.html
```

Open a report in your browser. Search, filter, expand evidence, and follow links between Bitcoin output records. The Bitcoin demo intentionally includes one unsupported template: **it writes the report and exits `2`**, demonstrating incomplete coverage. Expected results are documented beside the [fixture](examples/bitcoin/README.md).

No server, account, API key or target-project dependencies are needed. The program never executes source fixtures or connects to Bitcoin Core. For an installed command, run `python -m pip install .` in a virtual environment, then use `pq-radar`. Installation may contact a package index for build tooling; analysis itself is offline.

## Bitcoin Exposure Lens

A useful question is narrower than “is this wallet quantum-proof?”: **what key material is visible in these supplied outputs, and which hash commitments can be linked to it?**

| Evidence | What the tool checks |
| --- | --- |
| Public key visible | Recognized P2PK, canonical bare multisig or P2TR output; public-point encoding checks |
| Key linked across outputs | Exact `HASH160(SEC public key)` match from a supported P2PK/bare-multisig record to a P2PKH/P2WPKH record |
| Key hash only in this inventory | No match in that limited index; historical disclosure remains unknown |
| Script policy needs review | P2SH/P2WSH commitment; optional local redeem/witness scripts are hash-checked separately |
| Unsupported or invalid | Visible coverage gap; never silently classified as safe |

**Local knowledge is not evidence of public disclosure.** A supplied `witnessScript` can verify a P2WSH commitment without entering the public-key index. Taproot keys are visible but are not converted into alternate SEC encodings for cross-output matching. No transaction history or ownership is verified.

Use a local JSON export from your own Bitcoin Core wallet:

```bash
bitcoin-cli listunspent > utxos.json
python -m pqradar bitcoin utxos.json --format html --output bitcoin-report.html
python -m pqradar bitcoin utxos.json --format json --output bitcoin-report.json
```

The export's coverage depends on your wallet and RPC filters, including the default confirmation filter. Keep the original export private. This tool accepts public output data; it never needs a seed, private key, wallet backup or signing permission. Reports omit addresses, transaction IDs, amounts, descriptors, scripts, key bytes and input paths. Record indexes still correlate with the local input, so omission is **not an anonymity guarantee**.

[Input schema, categories, privacy and limits](docs/bitcoin-exposure.md) · [Bitcoin & PQC context](docs/bitcoin-and-pqc.md) · [Demo JSON report](docs/bitcoin-demo.json)

## Source cryptography inventory

```bash
python -m pqradar scan ../your-project --format json --output inventory.json
python -m pqradar scan ../your-project --format sarif --output inventory.sarif
```

Eleven stable rules identify API-call candidates and distinguish migration questions for RSA/ECC/DH, context review for AES/hashes, and integration review for ML-KEM/ML-DSA/SLH-DSA names. Findings include relative file, line/column, matched API, purpose, explanation, next step and primary references. Counts describe call expressions, not distinct assets or inventory completeness.

- **Python:** AST traversal with lexical import resolution. Parameters, local assignments, nested scopes, comprehensions, conditional imports and competing bindings are handled conservatively. Ambiguity suppresses a candidate, including a later reassignment in the same scope. This reduces known false positives at the cost of missed calls; it is not full dataflow analysis.
- **JS/TS:** literal API-call candidates from a lightweight tokenizer. It does not resolve imports or prove the called function's identity.
- **Bounded and read-only:** no target execution, HTTP/DNS or telemetry. Source reports omit snippets but retain relative filenames and API names. Hidden files, links, dependency directories and unsupported file types are excluded.

[Detection scope and threat model](docs/detection.md) · [Source demo JSON](docs/demo-report.json). Source scanning does not establish Bitcoin wallet exposure; the separate Bitcoin command inspects only supplied output evidence.

## Reports and automation

| Command | Formats | Optional review gate |
| --- | --- | --- |
| `scan` | Text, JSON, HTML, SARIF 2.1.0 | `--fail-on-migration` |
| `bitcoin` | Text, JSON, HTML | `--fail-on-public-key` for visible **or** linked keys |
| `bitcoin-scenario` | Text, JSON, HTML | `--fail-on-new-link` for new conditional key-hash links |

Exit codes: `0` = processing completed within supported scope; `1` = explicitly enabled review gate triggered; `2` = input/output error or incomplete coverage. Incomplete coverage takes precedence over all gates. Source scans with no eligible files also exit `2`; an empty Bitcoin array exits `0` and reports zero records. **None of these codes certifies security.**

Reports refuse overwrite unless `--force` is supplied and reject symbolic-link outputs. Newly created report files request owner-only permissions (`0600` on POSIX); existing permissions are preserved on explicit overwrite. Bitcoin input and scenario key files cannot be replaced by their own report. Use a stable checkout and private working directory; filesystem checks are not a sandbox against hostile concurrent changes.

## Develop and verify

```bash
python -m unittest discover -s tests -v
python -m compileall -q pqradar
python scripts/build_demos.py --check
```

Run `python scripts/check_browser_lab.py` with Node 20+ to compare the browser engine with Python. The optional Chrome smoke tests use Playwright and run in CI.

**146 tests** cover source scope resolution, key-hash vectors, exact/equivalent-encoding scenarios, point parity, baseline preservation, commitment boundaries, input protection, privacy, reports and CLI gates. CI is configured for Python 3.11–3.14. See the [verification record](docs/verification.md) for observed checks and their limits; test counts are not a precision benchmark or an independent audit.

```python
from pqradar import scan_directory
from pqradar.bitcoin import load_outputs

source_inventory = scan_directory("path/to/source")
bitcoin_evidence = load_outputs("utxos.json")
```

No signing, encryption, PQ primitives, speculative quantum-arrival dates or automated migration are implemented. Public-key presence does not prove a practical attack, and a hidden key does not establish post-quantum security. NIST's [migration project](https://www.nccoe.nist.gov/applied-cryptography/migration-to-pqc) provides wider planning context.

## Contribute

Useful first contributions include a synthetic false-positive fixture, a supported-script edge case, or an accessibility review. Larger proposals and acceptance criteria are in [ROADMAP.md](ROADMAP.md). Please never submit real wallet exports or private project data in public issues.

[MIT](LICENSE). Independent community software by [Andrés Bohórquez](https://github.com/andrsbv); not affiliated with or certified by NIST, Bitcoin Core or any employer.
