"""Replay NVIDIA/NVFlare #6081 on two sites with a shared grid."""

import csv
import sys
from itertools import product

import numpy as np
from nvflare.app_common.abstract.statistics_spec import (
    BinRange,
    Histogram,
    HistogramType,
)
from nvflare.app_common.statistics.numeric_stats import accumulate_hists_by_position
from nvflare.app_common.statistics.numpy_utils import get_std_histogram_buckets
from nvflare.app_opt.statistics.visualization.statistics_visualization import (
    Visualization,
)

EXTRAS = {"none": [], "neg": [-np.inf], "pos": [np.inf], "both": [-np.inf, np.inf]}


def trials(n, a, b):
    samples = {"A": EXTRAS[a], "B": EXTRAS[b]}
    midpoints = [(i + 0.5) / n for i in range(n)]
    bins = {}
    expected = {}
    for site, extra in samples.items():
        bins[site] = get_std_histogram_buckets(np.array(midpoints + extra), n, BinRange(0.0, 1.0))
        expected[site] = [1] * n
        expected[site][0] += -np.inf in extra
        expected[site][-1] += np.inf in extra

    combined = [x + y for x, y in zip(expected["A"], expected["B"])]
    grid = np.linspace(0, 1, n + 1).tolist()
    if combined[0] > 2:
        grid[0] = -np.inf
    if combined[-1] > 2:
        grid[-1] = np.inf

    for order in ("AB", "BA"):
        stats = {s: {"train": {"x": Histogram(HistogramType.STANDARD, bins[s])}} for s in order}
        config = {"x": {"bins": n, "range": [0.0, 1.0]}}
        agg = accumulate_hists_by_position(stats, config)["train"]["x"].bins
        counts = [int(cell.sample_count) for cell in agg]
        lows = [cell.low_value for cell in agg]
        if counts != combined or lows != grid[:-1] or [cell.high_value for cell in agg] != grid[1:]:
            raise ValueError(("aggregate", n, a, b, order))

        series = {s: {"train": bins[s]} for s in order}
        data = {"x": {"histogram": series}}
        frame = Visualization().get_histogram_dataframes(data)["x"]
        if frame.shape != (n, 2) or any(frame[s + "-train"].tolist() != expected[s] for s in order):
            raise ValueError(("site counts", n, a, b, order))
        index = frame.index.tolist()
        # Only for grids already checked by the aggregator above. Do not re-bin the samples.
        aligned = [min(bins[s][0].low_value for s in order), *index[1:]]
        if aligned != lows:
            raise ValueError(("candidate labels", n, a, b, order))
        yield (
            n,
            a,
            b,
            order,
            sum(counts),
            " ".join(map(str, counts)),
            index[0],
            lows[0],
            aligned[0],
        )


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        (
            "bins",
            "site_a",
            "site_b",
            "order",
            "total",
            "counts",
            "display_first",
            "aggregate_first",
            "candidate_first",
        )
    )
    for args in product((2, 3, 5, 8), EXTRAS, EXTRAS):
        out.writerows(trials(*args))
