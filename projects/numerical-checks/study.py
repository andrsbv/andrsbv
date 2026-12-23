"""Check D3 bin assignments against ordered binary64 cuts, without tolerances."""
import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
from bisect import bisect_right
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Git object IDs of the tested src/bin.js files, in main and PR 296 order.
BLOBS = ("4557e104bcbe8597bc3b920d2d3a3a278f2c554c", "6c44857b705c65410378e9edead67a35d2a19e46")
RANGES = {"positive": (0, 1), "negative": (-1, 0), "symmetric": (-1, 1),
          "shifted": (2, 3), "off_grid": ("0.013", "1.013")}
COUNTS = (5, 10, 20, 50, 100)


def designs():
    for name, ends in RANGES.items():
        for exponent in range(-6, 7):
            domain = [float(Decimal(x).scaleb(exponent)) for x in ends]
            for count in COUNTS:
                yield dict(name=name, exponent=exponent, domain=domain, count=count)


def run(tree, cases):
    result = subprocess.run(["node", str(HERE / "bins.mjs"), str(tree)],
                            input=json.dumps(cases), text=True, stdout=subprocess.PIPE, check=True)
    return json.loads(result.stdout)


def probe(case, cuts, *, inward=False):
    lo, hi = case["domain"]
    values = [v for x in cuts for v in
              (math.nextafter(x, -math.inf), x, math.nextafter(x, math.inf))]
    values.extend([math.nextafter(lo, hi if inward else -math.inf), lo, hi,
                   math.nextafter(hi, lo if inward else math.inf)])
    return dict(case, values=values)


def check_sources(base, proposal):
    for tree, blob in zip((base, proposal), BLOBS):
        data = (tree / "src/bin.js").read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != blob:
            raise ValueError(f"unexpected bin.js at {tree}")


def evaluate(base, proposal):
    check_sources(base, proposal)
    cases = list(designs())
    partitions = run(base, cases)
    if partitions != run(proposal, cases):
        raise ValueError("cuts differ across revisions")
    inputs = [probe(case, cuts) for case, cuts in zip(cases, partitions, strict=True)]
    results = run(base, inputs), run(proposal, inputs)
    for case, cuts, before, after in zip(inputs, partitions, *results, strict=True):
        lo, hi = case["domain"]
        expected = [bisect_right(cuts, x) if lo <= x <= hi else -1 for x in case["values"]]
        if before[1] != expected or after[1] != expected:
            raise ValueError(f"explicit threshold mismatch at {case['name']} {lo}, {hi}")
        row = dict(family=case["name"], exponent=case["exponent"], count=case["count"],
                   cuts=len(cuts), probes=len(expected))
        for revision, observed in (("main", before[0]), ("pr296", after[0])):
            mismatches = [i for i, (x, y) in enumerate(zip(observed, expected, strict=True)) if x != y]
            for j, name in enumerate(("below", "at", "above")):
                row[revision + "_" + name] = sum(i % 3 == j and i < 3 * len(cuts) for i in mismatches)
            row[revision + "_bounds"] = sum(i >= 3 * len(cuts) for i in mismatches)
        yield row


def report(rows, filename, check):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    target = HERE / filename
    if check:
        if target.read_text(encoding="ascii") != buf.getvalue():
            raise SystemExit(f"results changed in {filename}")
    else:
        target.write_bytes(buf.getvalue().encode("ascii"))
    print(len(rows), "histogram configurations per revision")
    for name in list(rows[0])[3:]:
        print(name, sum(row[name] for row in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("proposal", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report(list(evaluate(args.base, args.proposal)), "assignments.csv", args.check)


if __name__ == "__main__":
    main()
