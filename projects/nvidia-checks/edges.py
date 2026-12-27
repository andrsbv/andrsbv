"""Replay NVIDIA/NVFlare #6081 on two sites with a shared grid."""

import csv
import sys
from collections import Counter
from itertools import product

import numpy as np
import pandas as pd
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
LIMITS = BinRange(0.0, 1.0)


def keyed_counts(series, lower=-np.inf, upper=np.inf):
    """Sum counts on the sorted union of interval keys for a validated shared grid."""
    totals = Counter()
    for cells in series.values():
        for low, high, count in cells:
            key = (lower if low == -np.inf else low, upper if high == np.inf else high)
            totals[key] += int(count)
    return [totals[key] for key in sorted(totals)]


def trials(n, a, b):
    samples = {"A": EXTRAS[a], "B": EXTRAS[b]}
    midpoints = [(i + 0.5) / n for i in range(n)]
    bins = {}
    expected = {}
    for site, extra in samples.items():
        bins[site] = get_std_histogram_buckets(np.array(midpoints + extra), n, LIMITS)
        expected[site] = [1] * n
        expected[site][0] += -np.inf in extra
        expected[site][-1] += np.inf in extra

    combined = [x + y for x, y in zip(expected["A"], expected["B"])]
    grid = np.linspace(*LIMITS, n + 1).tolist()
    if combined[0] > 2:
        grid[0] = -np.inf
    if combined[-1] > 2:
        grid[-1] = np.inf

    reference = {}
    for order in ("AB", "BA"):
        stats = {s: {"train": {"x": Histogram(HistogramType.STANDARD, bins[s])}} for s in order}
        config = {"x": {"bins": n, "range": list(LIMITS)}}
        agg = accumulate_hists_by_position(stats, config)["train"]["x"].bins
        counts = [int(cell.sample_count) for cell in agg]
        lows = [cell.low_value for cell in agg]
        if counts != combined or lows != grid[:-1] or [cell.high_value for cell in agg] != grid[1:]:
            raise ValueError(("aggregate", n, a, b, order))

        # Compare key policies separately from the display labels. A missing key contributes zero.
        series = {s: bins[s] for s in order}
        raw = keyed_counts(series)
        lower_only = keyed_counts(series, LIMITS.min_value)
        both = keyed_counts(series, *LIMITS)
        if both != counts or any(sum(v) != sum(counts) for v in (raw, lower_only)):
            raise ValueError(("interval keys", n, a, b, order))

        data = {"x": {"histogram": {s: {"train": series[s]} for s in order}}}
        first = min(cells[0].low_value for cells in series.values())
        for mode in ("sample_count", "percent"):
            frame = Visualization().get_histogram_dataframes(data, display_format=mode)["x"]
            if mode == "sample_count":
                displayed = frame.index.tolist()
            elif frame.index.tolist() != displayed:
                raise ValueError(("display labels", n, a, b, order))
            for site in order:
                values = np.array(expected[site])
                if mode == "percent":
                    values = values / values.sum()
                np.testing.assert_allclose(frame[site + "-train"], values)
            aligned = frame.sort_index(axis=1)
            aligned.index = [first, *displayed[1:]]
            if aligned.shape != (n, 2) or aligned.index.tolist() != lows:
                raise ValueError(("candidate labels", n, a, b, order))
            if order == "AB":
                reference[mode] = aligned
            else:
                pd.testing.assert_frame_equal(reference[mode], aligned, check_exact=True)
        yield (
            n,
            a,
            b,
            order,
            sum(counts),
            " ".join(map(str, counts)),
            displayed[0],
            lows[0],
            first,
            " ".join(map(str, raw)),
            " ".join(map(str, lower_only)),
            " ".join(map(str, both)),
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
            "raw_key_counts",
            "lower_key_counts",
            "grid_key_counts",
        )
    )
    for args in product((2, 3, 5, 8), EXTRAS, EXTRAS):
        out.writerows(trials(*args))
