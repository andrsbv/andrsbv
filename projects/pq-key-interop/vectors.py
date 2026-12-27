"""Check the 14 public DER fixtures from apple/swift-crypto PR 511.

Python 3.11+ and OpenSSL 3.5.10 on Linux. No Swift build or network access.
Download PostQuantumDERVectors.swift at the pinned revision first.

    curl -fsSLO https://raw.githubusercontent.com/d-date/swift-crypto/20a4241f09ef28919c62507afa1a49b390f8829d/Tests/CryptoExtrasTests/PostQuantumDERVectors.swift
    python3 vectors.py PostQuantumDERVectors.swift
"""

import argparse
import base64
import hashlib
import re
import subprocess
import sys
from pathlib import Path

DIGEST = "6e8549fd7762ea4fcbbae94c54f3e738cfdad259e3a9aef3bbd5b84ea652297e"
ALGORITHMS = ("mldsa65", "mldsa87", "mlkem768", "mlkem1024")
NAMES = {alg + form for alg in ALGORITHMS for form in ("Seed", "Both", "Public")}
NAMES.update(("mldsa65Expanded", "mlkem768Expanded"))


def read_vectors(path: Path) -> dict[str, bytes]:
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != DIGEST:
        raise ValueError("Expected PostQuantumDERVectors.swift at 20a4241 with original line endings")
    # Read only multiline string literals. Never evaluate Swift source.
    matches = re.findall(r'static let (\w+) = """(.*?)"""', source.decode("utf-8"), re.DOTALL)
    if len(matches) != len(NAMES) or {name for name, _ in matches} != NAMES:
        raise ValueError("Unexpected list of fixtures")
    vectors = {}
    for name, body in matches:
        label = "PUBLIC KEY" if name.endswith("Public") else "PRIVATE KEY"
        lines = [line.strip() for line in body.strip().splitlines()]
        if lines[0] != f"-----BEGIN {label}-----" or lines[-1] != f"-----END {label}-----":
            raise ValueError(f"Unexpected PEM label for {name}")
        vectors[name] = base64.b64decode("".join(lines[1:-1]), validate=True)
    return vectors


def check(vectors: dict[str, bytes]) -> None:
    for name, der in sorted(vectors.items()):
        algorithm = next(a for a in ALGORITHMS if name.startswith(a))
        public = name.endswith("Public")
        command = ["openssl", "pkey", "-inform", "DER", "-outform", "DER", "-pubout"]
        if public:
            command.append("-pubin")
        result = subprocess.run(command, input=der, stdout=subprocess.PIPE, check=True)
        expected = vectors[algorithm + "Public"]
        if result.stdout != expected:
            raise ValueError(f"{name}: SPKI differs from {algorithm}Public")
        operation = "re-encoded" if public else "derived"
        print(f"{name:20s} {operation:10s} {len(expected):4d} bytes   match")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    vectors = read_vectors(parser.parse_args().fixture)
    print(subprocess.check_output(["openssl", "version"], text=True).strip(), file=sys.stderr)
    check(vectors)
    print(f"{len(vectors)} public-key encodings matched")
