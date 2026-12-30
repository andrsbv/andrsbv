"""Check DER ASCII round trips on CFSSL certificates and public keys."""

import argparse
from collections import defaultdict
import csv
import io
from pathlib import Path
import ssl
import tempfile

from replay import CFSSL, HERE, ROUNDS, issue, require_source, run

BASE = "5d9afa7e1c505e66c7864822cafe581c38088e62"
PATCH = "f42de4f60de18ad73f0599c4dd6ecabc71019a53"


def inputs(tmp, cfssl):
    issue(tmp, cfssl)
    for path in sorted(tmp.glob("*/*.pem")):
        yield "certificate", path.stem, ssl.PEM_cert_to_DER_cert(path.read_text())
    for path in sorted(tmp.glob("*/*.spki")):
        yield "SPKI", path.stem, path.read_bytes()
    for size in (512, 768, 1024):
        name = f"ml-kem-{size}"
        for _ in range(ROUNDS):
            private = run("openssl", "genpkey", "-algorithm", name)
            yield "SPKI", name, run("openssl", "pkey", "-pubout", "-outform", "DER", data=private)


def measure(tmp, cfssl, original, proposed):
    baseline, assemble, candidate = tmp / "original", tmp / "ascii2der", tmp / "candidate"
    run("go", "build", "-o", baseline, "./cmd/der2ascii", cwd=original)
    run("go", "build", "-o", assemble, "./cmd/ascii2der", cwd=original)
    run("go", "build", "-o", candidate, "./cmd/der2ascii", cwd=proposed)
    widths = defaultdict(list)
    for kind, name, der in inputs(tmp, cfssl):
        flat = run(candidate, data=der)
        wrapped = run(candidate, "-wrap-hex", data=der)
        if flat != run(baseline, data=der):
            raise ValueError(f"default output changed for {name}")
        for label, text in (("default", flat), ("wrapped", wrapped)):
            if run(assemble, data=text) != der:
                raise ValueError(f"{label} round trip failed for {name}")
        widths[kind, name].append(tuple(max(map(len, s.splitlines())) for s in (flat, wrapped)))
    if len(widths) != 27 or any(len(v) != ROUNDS for v in widths.values()):
        raise ValueError("expected 20 certificate groups and 7 public key groups")
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["kind", "fixture", "trials", "default_identical", "der_round_trips"])
    for (kind, name), pairs in sorted(widths.items()):
        writer.writerow([kind, name, len(pairs), len(pairs), len(pairs) * 2])
    # Line lengths can depend on random bytes and how nested data is rendered.
    # Display the observed ranges separately from the deterministic checks.
    for name in ("mldsa44-mldsa44", "mldsa65-mldsa65", "mldsa87-mldsa87", "ml-kem-768"):
        values = widths["SPKI" if name.startswith("ml-kem") else "certificate", name]
        print(name, "longest lines (bytes), default and wrapped", sorted(set(values)))
    return out.getvalue().encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cfssl", "original", "proposed"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--write", action="store_true", help="record a new complete run")
    args = parser.parse_args()
    sources = [p.resolve() for p in (args.cfssl, args.original, args.proposed)]
    for path, revision in zip(sources, (CFSSL, BASE, PATCH)):
        require_source(path, revision)
    with tempfile.TemporaryDirectory() as work:
        result = measure(Path(work).resolve(), *sources)
    target = HERE / "wrap.csv"
    if args.write:
        target.write_bytes(result)
    if target.read_bytes() != result:
        raise SystemExit("round-trip counts differ from wrap.csv")
    print("135 unchanged defaults and 270 byte-identical DER round trips.")


if __name__ == "__main__":
    main()
