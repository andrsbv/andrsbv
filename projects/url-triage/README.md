# URL Triage

**Inspect suspicious links without opening them. Explain every signal.**

Offline URL analysis for defenders, students and developers. The CLI and Python API expose transparent, reviewable indicators without DNS lookups, HTTP requests, API keys or runtime dependencies.

Python 3.11+ · MIT · Early release: 0.1.0

[**Open the offline review**](https://andrsbv.github.io/andrsbv/projects/url-triage/docs/review.html) · Choose **Highlight hosts** to see which part of each redacted address is the destination. Select **Highest score first** to rank valid rows, preserve input order for ties and leave invalid records last. Select it again to restore the original order. The filters and open rows stay in place. The report contains defanged text and no active links. It retains hostnames, so review it before sharing.

## Quick start

```bash
python -m urltriage 'hxxp://trusted.example@192.0.2.1:8080/update.exe'
python -m urltriage --file examples/urls.txt --format json
python -m urltriage --file examples/urls.txt --format csv
python -m urltriage --file examples/urls.txt --format html > review.html
```

Run these commands from this project directory. Optionally install with `python -m pip install .` in a virtual environment to get the `url-triage` command. Installation may fetch build tooling; analysis itself never uses the network.

Example result for the first command:

```text
hxxp://[credentials-redacted]@192[.]0[.]2[.]1:8080/[path-redacted]
Assessment: needs_review | Indicator score: 70/100
```

The complete report explains each contribution to the score. It does **not** call a URL malicious or safe. The score is an uncalibrated indicator sum, not a phishing probability, ML model output or validated detection rate.

## Signals

| Signal | Weight | Meaning |
| --- | ---: | --- |
| Embedded user information | 25 | Text before the final `@` is not the destination host |
| Latin/Greek/Cyrillic mixing within a label | 20 | Visual comparison may be difficult |
| IP literal | 15 | The destination is an IP instead of a domain |
| Executable-looking path extension | 15 | Content was not fetched or verified |
| HTTP | 10 | No TLS transport encryption |
| Nondefault port, many labels, many hyphens, long URL, embedded query URL | 5 each | Weak structural indicators; legitimate uses are common |
| Internationalized domain or local/non-global IP context | 0 | Informational, not inherently malicious |

Scores: `0` → `no_obvious_indicators`, `1–24` → `indicators_present`, `25–100` → `needs_review`. Invalid/unsupported inputs return `score: null`, not zero. IDNs and valid Unicode domains are not penalized merely for being internationalized.

## Automation and library API

```bash
python -m urltriage --file urls.txt --format json --fail-on review
```

Use `--file -` for standard input. Files contain one URL per line; blank lines are ignored. Provide either URL arguments or a file, not both. Quote URL arguments so shell metacharacters are not interpreted; use a file/stdin for sensitive links to avoid shell history.

Exit codes: `0` = processed, `1` = opt-in review threshold reached, `2` = malformed input or I/O error. Invalid inputs take precedence over the review gate. A batch containing invalid URLs still reports its valid rows, except resource-limit errors, which reject the batch before output.

```python
from urltriage import analyze_url

report = analyze_url("https://example.com/")
print(report.assessment)
print(report.to_dict())
```

Reports include a schema version, tool version, exact-input SHA-256, canonical ASCII host, score and findings. The display URL is defanged. User information, the non-root path, query and fragment are redacted in all reports. **The hostname and input hash are still information about the case, not anonymized data.**

## Limits

- No page analysis, redirect expansion, reputation, domain registration, DNS or certificate checks.
- No full Public Suffix List, brand database or comprehensive Unicode-confusable detection.
- Python's standard-library IDNA codec is not equivalent to every browser's URL/UTS 46 processing.
- Explicit HTTP(S) schemes are required. `hxxp(s)://` and `[.]` are the supported defang conventions. No missing scheme is guessed.
- Backslashes, invisible control/format characters, malformed ports, alternative numeric IP representations and malformed percent escapes are rejected conservatively.
- Maximum URL length: 8,192 characters. Maximum batch: 1,000 URLs. Findings are deterministic for a given tool/Python version; standard-library IP classification may change across Python versions.
- This is a triage aid, **not an SSRF filter, navigation allowlist, antivirus or phishing verdict**. Zero indicators cannot establish safety.

Python notes that URL parsing does not itself validate input: [urllib.parse security](https://docs.python.org/3.12/library/urllib.parse.html#url-parsing-security). This project adds conservative checks but does not claim full equivalence to browser parsing.

## Verification and contribution

```bash
python -m unittest discover -s tests -v
```

Tests exercise URL ambiguity, IDNs, IPv6, redaction, terminal-control handling, CSV output, bounded batches, exit codes and 500 seeded adversarial inputs. See [CONTRIBUTING.md](CONTRIBUTING.md) for improvements and [SECURITY.md](SECURITY.md) for sensitive reports.

## Próximos aportes · Proposed work

- Explainable Unicode-confusable comparisons with a versioned data source.
- Spanish output while keeping stable machine-readable finding codes.
- A labelled synthetic evaluation corpus for false-positive analysis; no accuracy claims without measurement.

These are proposals, not current capabilities. [MIT license](LICENSE).

