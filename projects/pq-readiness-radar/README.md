# PQ Readiness Radar

**Find cryptographic API calls. Build a reviewable post-quantum migration inventory.**

An offline CLI that scans Python and JavaScript/TypeScript source and produces a clear HTML report, JSON inventory or SARIF output. Built for maintainers, AppSec teams and students who need to understand **where to start** a PQC migration.

Python 3.11+ · Zero runtime dependencies · MIT · Early release: 0.1.0

[Español](docs/README.es.md) · [Detection scope](docs/detection.md) · [Bitcoin & PQC](docs/bitcoin-and-pqc.md) · [Contributing](CONTRIBUTING.md)

**Visual demo:** [open the live report](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html) · [self-contained HTML file](docs/demo-report.html) · [matching JSON inventory](docs/demo-report.json). The hosted demo uses synthetic fixtures. Download the HTML to review it offline.

## Try it in a minute

```bash
git clone https://github.com/andrsbv/andrsbv.git
cd andrsbv/projects/pq-readiness-radar
python -m pqradar scan examples/demo-project
python -m pqradar scan examples/demo-project --format html --output report.html
```

Open `report.html` in a browser. It includes search, category filters, per-finding evidence, source references and a print view. No server, account, API key or target-project dependencies are needed. The demo files are **synthetic source fixtures**; the scanner reads them without running their imports or calls.

For an installed command, run `python -m pip install .` in a virtual environment, then use `pq-radar scan PATH`. Installation can contact a package index for build tooling; **scanning itself is offline**. The source command above works without installation.

## What you get

| Output | Useful for |
| --- | --- |
| HTML | Reviewing an inventory with engineers and system owners |
| JSON | Reproducible automation and inventory pipelines |
| SARIF 2.1.0 | Feeding compatible code-scanning tools; upload is an explicit separate step |
| Text | Quick local investigation |

```bash
python -m pqradar scan ../your-project --format json --output inventory.json
python -m pqradar scan ../your-project --format sarif --output inventory.sarif
python -m pqradar scan ../your-project --fail-on-migration
```

Reports refuse to overwrite existing files unless `--force` is supplied. Exit codes: `0` = supported scan completed, `1` = opt-in migration gate triggered, `2` = input/output error, incomplete scan or no supported files. A normal exit does **not** mean secure or quantum-resistant.

## Useful distinctions, explicit evidence

| Candidate | Review category | Next question |
| --- | --- | --- |
| RSA, EC, ECDSA, EdDSA, DH/X25519 | Plan migration | Which protocol and key purpose are involved? |
| secp256k1 | Plan migration | Which application or protocol uses the curve? |
| AES, SHA-256/384/512 | Review context | What are the key size, mode and security purpose? |
| ML-KEM, ML-DSA, SLH-DSA names | Verify PQC integration | Is the actual implementation, parameter set and protocol appropriate? |

Each finding includes a stable rule ID, relative file path, line/column, detector type, matched API, explanation, next step and primary references. Findings are **source candidates**, not confirmed runtime use. The project does not assign a speculative “quantum safety percentage.”

ML-KEM is a key-establishment mechanism; ML-DSA and SLH-DSA are signature schemes. They are not interchangeable and cannot generally replace existing algorithms by changing a string. NIST's migration work identifies cryptographic discovery as a practical starting point: [NCCoE project](https://www.nccoe.nist.gov/applied-cryptography/migration-to-pqc), [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final). Check those publications and their errata when implementing a migration.

## Detection coverage

- **Python:** AST-based matches of an explicit API registry with common import aliases. Comments and docstrings are excluded. Scope and alias rebinding are not resolved.
- **JS/TS:** literal first-argument calls such as `generateKeyPairSync('rsa', ...)`. Comments and quoted documentation strings are excluded. This is a lightweight tokenizer, not a full parser or import resolver.
- **Private by default:** no HTTP/DNS, target-code execution, telemetry or source snippets in reports. Filenames and matched API names remain visible.
- **Bounded:** 1 MB/file, 20 MB total source bytes, 5,000 eligible files and 2,000 findings. Errors and truncation are visible in coverage and cause exit `2`.
- **Excluded:** hidden files/directories, symlinks, installed dependencies and unsupported file types. Source-only scanning is not a complete organizational cryptographic inventory.

See [detection.md](docs/detection.md) for exact limitations, false positives, missed patterns and the threat model. **Zero findings is not evidence of post-quantum security.** This tool does not implement cryptographic algorithms, certify systems, inspect wallets or predict when quantum attacks become practical.

## Develop and verify

```bash
python -m unittest discover -s tests -v
python -m compileall -q pqradar
```

The test suite covers API identification, negative examples, precise locations, input bounds, symlinks/FIFOs, incomplete coverage, HTML escaping, SARIF locations and CLI exit behavior. CI is configured for Python 3.11–3.14 on Ubuntu. See [verification](docs/verification.md) for what was actually run locally.

```python
from pqradar import scan_directory, scan_source

inventory = scan_directory("path/to/source")
candidates = scan_source("import hashlib\nhashlib.sha256(b'example')", "sample.py")
```

## Community roadmap

Implemented: source discovery, 11 review rules, HTML/JSON/SARIF, safe demo fixtures, tests and contribution templates.

Open work is tracked in [ROADMAP.md](ROADMAP.md): scope-aware Python resolution, a real JS/TS parser, certificate/dependency inventory and a versioned CBOM adapter. These are proposals, **not existing capabilities**. Reproducible false-positive reports and small detector fixtures are particularly useful first contributions.

## License

[MIT](LICENSE). An independent community project by [andrsbv](https://github.com/andrsbv); not affiliated with or certified by NIST, Bitcoin Core or any employer.

