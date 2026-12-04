<div align="center">

# Andrés Bohórquez

**Security engineering · Post-quantum readiness · Open-source tools**

Building practical tools that turn security questions into explainable, reviewable evidence.

[Projects](#working-security-tools) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Contact](mailto:andbvill@espol.edu.ec)

</div>

---

## Working security tools

### [PQ Readiness Radar](projects/pq-readiness-radar) · Post-quantum migration discovery

**Where does a codebase use cryptography, and what should be reviewed before a PQC transition?**

An offline source scanner for Python and JavaScript/TypeScript. It identifies cryptographic API-call candidates, explains their purpose and produces a searchable HTML report, JSON inventory or SARIF output.

- Differentiates RSA/ECC/DH migration candidates from AES/hash context review.
- Maps review guidance to ML-KEM, ML-DSA and SLH-DSA using primary references.
- Includes file/line evidence, explicit coverage limits, synthetic examples and 43 automated tests.
- Documents the Bitcoin/secp256k1 context without making wallet-exposure or “quantum-proof” claims.

**Status:** working 0.1.0; early community release.  
[Code & quick start](projects/pq-readiness-radar) · [Demo report](projects/pq-readiness-radar/docs/demo-report.html) · [Detection scope](projects/pq-readiness-radar/docs/detection.md) · [Español](projects/pq-readiness-radar/docs/README.es.md)

### [URL Triage](projects/url-triage) · Explainable, offline link analysis

**What makes a suspicious link worth investigating, without visiting it?**

A CLI and Python library that explains URL structure, handles defanged indicators and exports text, JSON or CSV. It never opens the submitted links.

- Flags embedded credentials, IP literals, mixed-script hostnames and other documented signals.
- Redacts credentials, paths, queries and fragments in reports.
- Includes 40 automated tests, malformed-input cases and 500 seeded adversarial inputs.
- Uses transparent indicator weights; does not present scores as phishing probabilities.

**Status:** working 0.1.0; early community release.  
[Code & quick start](projects/url-triage) · [Contribution guide](projects/url-triage/CONTRIBUTING.md) · [Español](projects/url-triage/docs/README.es.md)

## Try the projects

Both tools are maintained as separate Python packages in this repository. They need Python 3.11+ and have no runtime dependencies.

```bash
git clone https://github.com/andrsbv/andrsbv.git
cd andrsbv/projects/pq-readiness-radar
python -m pqradar scan examples/demo-project --format html --output report.html
```

For URL analysis, run `python -m urltriage --file examples/urls.txt --format json` from `projects/url-triage`. Each project includes its own MIT license, tests, security policy and setup instructions.

## More work

| Project | Focus | Technology |
| --- | --- | --- |
| [EDO Lab](https://github.com/andrsbv/edo-primer-orden-lab) | Interactive, Spanish-language exponential growth and decay laboratory | React · TypeScript |
| [Django Data Monitor](https://github.com/andrsbv/django_data_monitor) | Data dashboard backend prototype | Python · Django |
| [Lost 2 Find](https://github.com/andrsbv/lost-2-find) | Lost-and-found application prototype | React · TypeScript · Supabase |

## How I approach security work

- Start with a concrete user problem and a reproducible example.
- Keep evidence, assumptions and detection limits visible.
- Test failure modes and make tools easy to run locally.
- Welcome small, documented community contributions.

**Tools I work with:** Python · TypeScript / JavaScript · React · Node.js · SQL · Linux · Git.

## Contribute

Useful starting points: synthetic false-positive examples, parser edge cases, accessible report layouts and Spanish documentation. See the [PQC roadmap](projects/pq-readiness-radar/ROADMAP.md) for proposed work, clearly separated from shipped features.

Open an [issue](https://github.com/andrsbv/andrsbv/issues) or a focused pull request. Please use synthetic examples and keep credentials, wallet seeds and employer data out of public reports.

---

<div align="center"><sub>Guayaquil, Ecuador · Security tools built to be inspected, tested and improved.</sub></div>

