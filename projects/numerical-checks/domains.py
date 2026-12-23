"""Compare fixed and automatic D3 domains on exactly the same tagged inputs."""
import argparse
import math
from bisect import bisect_right
from pathlib import Path

from study import check_sources, designs, probe, report, run


def errors(pair, values, cuts):
    numeric, explicit = pair
    expected = [bisect_right(cuts, x) for x in values]
    if explicit != expected:
        raise ValueError("explicit thresholds disagree with binary search")
    return {i for i, (a, b) in enumerate(zip(numeric, expected, strict=True)) if a != b}


def check_example(base, proposal):
    """Check the three observations and bin labels shown in the live demo."""
    cases = [dict(domain=[-1, 1], count=10, automatic=mode) for mode in (False, True)]
    values = [-1, math.nextafter(1, 0), 1]
    inputs = [dict(c, values=values) for c in cases]
    for tree in (base, proposal):
        fixed, auto = run(tree, cases)
        if (fixed[-2:] != [0.6, 0.8] or auto["cuts"] != fixed + [1]
                or auto["extent"] != [-1, 1.2]):
            raise ValueError("unexpected bins for the maximum example")
        direct, inferred = run(tree, inputs)
        numeric = [0, 10, 10] if tree == base else [0, 9, 10]
        if direct != [[0, 9, 9], [0, 9, 9]] or inferred != [numeric, [0, 9, 10]]:
            raise ValueError("the maximum example no longer matches the demo")


def evaluate(base, proposal):
    check_sources(base, proposal)
    check_example(base, proposal)
    cases = list(designs())
    # Interleave the two modes so neighboring records always refer to one design.
    specs = [dict(case, automatic=mode) for case in cases for mode in (False, True)]
    partitions = run(base, specs)
    if partitions != run(proposal, specs):
        raise ValueError("partitions differ across revisions")
    inputs = []
    for case, cuts, auto in zip(cases, partitions[::2], partitions[1::2], strict=True):
        lo, hi = case["domain"]
        if cuts != [x for x in auto["cuts"] if lo < x < hi]:
            raise ValueError(f"interior thresholds changed for {case}")
        tagged = probe(case, cuts, inward=True)
        values = tagged["values"]
        if (min(values), max(values)) != (lo, hi):
            raise ValueError("test points changed the observed extent")
        inputs.extend((tagged, dict(tagged, automatic=True)))

    before, after = run(base, inputs), run(proposal, inputs)
    if len(before) != len(inputs) or len(after) != len(inputs):
        raise ValueError("missing histogram")
    for i in range(0, len(inputs), 2):
        case = inputs[i]
        lo, hi = case["domain"]
        values = case["values"]
        fixed, auto = partitions[i], partitions[i + 1]
        inferred = auto["cuts"]
        fixed_errors = errors(before[i], values, fixed)
        auto_errors = errors(before[i + 1], values, inferred)
        added = auto_errors - fixed_errors
        # An endpoint may become a cut. A different correct index is not an error.
        near_max = {j for j in added if hi in inferred and values[j] == math.nextafter(hi, lo)}
        yield dict(family=case["name"], exponent=case["exponent"], count=case["count"],
                   probes=len(values), max_is_cut=int(hi in inferred),
                   fixed_base=len(fixed_errors), auto_base=len(auto_errors),
                   shared=len(fixed_errors & auto_errors), fixed_only=len(fixed_errors - auto_errors),
                   auto_only=len(added), just_below_max=len(near_max),
                   fixed_pr296=len(errors(after[i], values, fixed)),
                   auto_pr296=len(errors(after[i + 1], values, inferred)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("proposal", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report(list(evaluate(args.base, args.proposal)), "domains.csv", args.check)
