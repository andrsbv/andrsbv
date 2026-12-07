# Source detection scope and threat model

This document covers `scan`. The separate `bitcoin` command has its own [evidence model and input bounds](bitcoin-exposure.md).

## What is being counted

A finding is one recognized API-call expression at a source location. Nested expressions can produce multiple findings: key generation and curve selection are distinct candidates, not necessarily distinct cryptographic assets. Counts are not percentages of cryptographic inventory completeness or security scores.

The complete Python registry and rule text are in [`pqradar/rules.py`](../pqradar/rules.py). JS/TS recognition is in [`pqradar/scanner.py`](../pqradar/scanner.py). Stable rule IDs:

| Rule | Candidate | Category |
| --- | --- | --- |
| PQR001 | RSA | Migration |
| PQR002 | General elliptic-curve key generation | Migration; purpose unknown |
| PQR003 | ECDSA | Migration; signature |
| PQR004 | Ed25519 / Ed448 | Migration; signature |
| PQR005 | DH / ECDH / X25519 / X448 | Migration; key agreement |
| PQR006 | secp256k1 configuration | Migration; protocol review |
| PQR007 | AES | Context review |
| PQR008 | SHA-256 / SHA-384 / SHA-512 | Context review |
| PQR009 | ML-KEM | PQC integration candidate |
| PQR010 | ML-DSA | PQC integration candidate |
| PQR011 | SLH-DSA | PQC integration candidate; JS/TS literal API only |

## Known false positives and omissions

- Python imports are resolved per lexical scope. Parameters, assignments/deletions, loops, exception aliases, pattern bindings, lambdas, classes and comprehensions can block resolution. Only one unconditional import with no competing binding is trusted in a scope. A later reassignment suppresses earlier calls too; this deliberately trades recall for fewer known false positives.
- Conditional imports and wildcard scopes are not trusted. Attribute writes, assignment expressions and global/nonlocal declarations conservatively suppress the affected root name across the file. Calls in separate sibling functions do not share local imports.
- Dynamic mutation (`setattr`, `exec`, writes through another alias), package origin and runtime reachability remain unproven. Same-named local packages, monkey patches and unreachable code can still produce false positives. Deferred function calls may resolve a module import appearing after the function definition; invocation timing is not analyzed.
- Python wildcard imports, dynamic imports, wrappers, object dataflow, serialized/imported keys and aliases assigned at runtime are not followed. A library may hide cryptography internally.
- JS/TS calls are token candidates, not semantically resolved Node.js imports. Same-named application functions and some regular-expression literals can produce false positives. Aliased functions, computed calls, dynamic algorithm arguments, template interpolation and Web Crypto objects can be missed.
- No certificate parsing, binary scanning, TLS negotiation, dependency inventory, network probes, cloud/KMS inspection, key-size validation or cryptographic execution occurs.
- Unsupported, hidden and dependency directories are excluded deliberately and counted separately. `.gitignore` is not interpreted. Select a narrow source root if you need a restricted scan.
- Parse failures, unreadable supported files and resource limits set `coverage.incomplete=true` and exit `2`. Intentional exclusions do not; even a completed supported-source scan is only partial organizational coverage.

## Handling untrusted projects

The scanner reads regular UTF-8 source files without importing them. It skips symbolic links and special files. `O_NOFOLLOW`, where available, reduces last-component symlink races; this is not a sandbox against concurrently changing parent directories or a hostile operating system. Scan a stable checkout with appropriate local permissions.

Limits: 1,000,000 bytes/file, 20,000,000 total bytes, 5,000 eligible source files, 2,000 findings. A file causing the total-byte cap to be exceeded is not analyzed. Directory enumeration and parser memory still depend on the source tree; the tool is not a multi-tenant service isolation boundary.

Reports contain relative filenames, line numbers and matched API names, **not full source snippets or key material**. Filenames themselves may be sensitive. Treat reports as security inventory information before sharing them. HTML content is escaped and uses a restrictive Content Security Policy; the report needs no external assets. Source references are ordinary links that only contact external sites when clicked.

## Policy choices

Recommendations are review guidance, not automated cryptographic replacements or compliance determinations. RSA and general EC key generation do not disclose key purpose, so the guidance explicitly asks the reviewer to determine it. PQC names identify candidates, not FIPS validation. SHA-256/AES are not classified as equivalent to RSA/ECC quantum-key-recovery exposure.

The source scanner does not execute cryptographic operations. No quantum-arrival deadline is assigned. Production migration requires domain expertise, appropriate implementations and protocol-level interoperability testing.

