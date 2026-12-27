"""Validate both NVIDIA datasets and select the recorded cases shown in the portfolio."""

import csv
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "projects/nvidia-checks"


def connector_cases():
    with (ROOT / "tls.csv").open(encoding="ascii") as stream:
        rows = list(csv.DictReader(stream))
    data = {(r["connector"], r["input"]): r for r in rows}
    assert len(rows) == len(data) == 94
    expected = {"absent": None, "empty": None}
    for value in ("1", "true", "yes", "on", "0", "false", "no", "off"):
        truth = "true" if value in {"1", "true", "yes", "on"} else "false"
        for case in (value, value.upper(), value.capitalize()):
            expected[repr(case)] = truth
            expected[repr(f" {case} ")] = truth
    expected.update({repr(s): "reject" for s in ("ture", "enabled", "required", "2", "   ")})
    cases = []
    for label, answer in expected.items():
        group = "default" if answer is None else "invalid" if answer == "reject" else "boolean"
        case = [label, group]
        for connector, default in (("clickhouse", "true"), ("heavydb", "unset")):
            row = data[connector, label]
            assert row["group"] == group
            assert row["expected"] == row["review"] == (answer or default)
            assert row["base"] in {"true", "false", "unset"}
            case.extend([row["base"], row["review"]])
        cases.append(case)
    assert len(cases) == 47
    assert [sum(row[i] == row[i + 1] for row in cases) for i in (2, 4)] == [42, 29]
    return cases


def histogram_pair():
    with (ROOT / "edges.csv").open(encoding="ascii") as stream:
        rows = list(csv.DictReader(stream))
    data = {(int(r["bins"]), r["site_a"], r["site_b"], r["order"]): r for r in rows}
    assert len(rows) == len(data) == 128
    flags = ("none", "neg", "pos", "both")
    for n, a, b, order in product((2, 3, 5, 8), flags, flags, ("AB", "BA")):
        r = data[n, a, b, order]
        counts = [2] * n
        counts[0] += sum(x in {"neg", "both"} for x in (a, b))
        counts[-1] += sum(x in {"pos", "both"} for x in (a, b))
        assert int(r["total"]) == sum(counts)
        assert list(map(int, r["counts"].split())) == counts
        # A lone infinity splits its outer bin into two keys. The negative
        # infinity sorts first, while the positive infinity sorts last.
        left = [2, 1] if counts[0] == 3 else counts[:1]
        right = [1, 2] if counts[-1] == 3 else counts[-1:]
        assert list(map(int, r["raw_key_counts"].split())) == left + counts[1:-1] + right
        assert list(map(int, r["lower_key_counts"].split())) == counts[:-1] + right
        assert list(map(int, r["grid_key_counts"].split())) == counts
        first = a if order == "AB" else b
        assert r["display_first"] == ("-inf" if first in {"neg", "both"} else "0.0")
        assert r["aggregate_first"] == r["candidate_first"] == ("-inf" if counts[0] > 2 else "0.0")
    pair = [data[2, "none", "neg", order] for order in ("AB", "BA")]
    return [[r["counts"], r["display_first"], r["aggregate_first"]] for r in pair]


if __name__ == "__main__":
    connector_cases()
    histogram_pair()
    print("94 connector cases and 64 site-order pairs verified")
