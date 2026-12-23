# Numerical checks for D3 and SciPy

[Interactive examples](https://andrsbv.github.io/andrsbv/#contributions) · [D3 fixed limits](assignments.csv) · [D3 paired limits](domains.csv) · [SciPy results](odds.csv)

## D3 histogram boundaries

I tested [Fil's proposed change in d3-array #296](https://github.com/d3/d3-array/pull/296) against [its base](https://github.com/d3/d3-array/commit/24c015e4d894ee44af6cf6a2cc9e300b1885b0d9). The problem is described in [#295](https://github.com/d3/d3-array/issues/295). In the unit interval, the floating-point result of `0.3 * 3` is the representable number just below 0.9. The fast index calculation can round it into the next bin. The count total stays correct.

[study.py](study.py) uses Python's `math.nextafter` to probe both neighbors of every internal cut. [bins.mjs](bins.mjs) runs each revision on these tagged inputs using a threshold count, then again using the explicit cuts. Python's `bisect_right` checks the expected index independently. Equality goes to the right. The domain maximum belongs to the final bin. Values just outside either end must be excluded. The script also checks that the two revisions return the same cuts and that no input is assigned twice.

| Probe | Trials per revision | Base mismatches | Proposed mismatches |
| --- | ---: | ---: | ---: |
| Immediately below a cut | 11,622 | 2,527 | 0 |
| Exactly at a cut | 11,622 | 0 | 0 |
| Immediately above a cut | 11,622 | 0 | 0 |
| Two endpoints and their outside neighbors | 1,300 | 0 | 0 |
| **Total** | **36,166** | **2,527** | **0** |

Explicit thresholds agreed with the reference in both revisions. Across 325 configurations, 149 had a mismatch on the base. Breaking the errors down by domain gives another way to target regression tests.

| Domain before scaling | Cuts | Base mismatches |
| --- | ---: | ---: |
| [0, 1] | 2,340 | 118 |
| [−1, 0] | 2,340 | 989 |
| [−1, 1] | 2,197 | 1,420 |
| [2, 3] | 2,340 | 0 |
| [0.013, 1.013] | 2,405 | 0 |

Multiply the five domains by each power of ten from −6 through 6. Request 5, 10, 20, 50 and 100 thresholds. D3 selects its own ticks, so the requested count can differ from the number of cuts. Each CSV row records one configuration. Repeated inputs across configurations count as separate probes. These deliberately difficult inputs measure boundary behavior, not the error rate of a typical dataset. This test fixes the domain and does not test automatic domain extension.

### Reproduce the D3 experiment

Run from this folder with Python 3.10+ and Node.js 20+. The study uses standard libraries and the two D3 source trees. No npm install or build is needed.

```sh
work=$(mktemp -d)
git clone --no-checkout https://github.com/d3/d3-array.git "$work/base"
git -C "$work/base" fetch origin refs/pull/296/head
git -C "$work/base" checkout --detach 24c015e4d894ee44af6cf6a2cc9e300b1885b0d9
git -C "$work/base" worktree add --detach "$work/proposal" 0d80c4e28bdec3d4c5bde4695343f131a99c15a5
python3 study.py "$work/base" "$work/proposal" --check
```

Recorded with Node.js 24.24.0 and Python 3.12. The script checks the Git blob IDs of both `src/bin.js` files. Omit `--check` to regenerate the CSV. The implementation change belongs to Fil. My contribution is the independent test and analysis.

## When the maximum becomes a cut

[Try the three-point example](https://andrsbv.github.io/andrsbv/#domains) · [Paired data](domains.csv) · [Code](domains.py) · [Original fixed-domain report on D3](https://github.com/d3/d3-array/pull/296#issuecomment-7979121829)

In a second experiment I kept the **same observations** in both modes and let D3 choose the domain in one of them. The test distinguishes a legitimate change of bin from a rounding error. The maximum moved to a new bin in 260 of the 325 configurations. Each mode must agree with binary search on **its own** boundaries.

| Base behavior on a tagged observation | Observations | Mismatches with PR 296 |
| --- | ---: | ---: |
| Correct in both modes | 33,356 | 0 |
| Incorrect in both | 2,527 | 0 |
| Incorrect only with automatic limits | 283 | 0 |
| Incorrect only with fixed limits | 0 | 0 |

The 283 additional errors split into two groups. **125** were immediately below the observed maximum, which became a cut. The other **158** occurred inside scaled copies of [0.013, 1.013]. For those intervals the fixed lower bound misses the first tick. Automatic limits align it to a tick and activate the fast indexing path. Passing the returned boundaries explicitly agreed with binary search throughout.

### Minimal example

From either D3 checkout, run the following with `node --input-type=module`.

```js
import bin from "./src/bin.js";

const data = [-1, 1 - Number.EPSILON / 2, 1];
for (const automatic of [false, true]) {
  const histogram = bin().thresholds(10);
  if (!automatic) histogram.domain([-1, 1]);
  const lastTwo = histogram(data).slice(-2);
  console.log(lastTwo.map(b => [b.x0, b.x1, b.length]));
}
```

With fixed limits, the final bin [0.8, 1] contains both positive values. With automatic limits, D3 extends the upper limit to 1.2 and splits those values at 1. The correct counts in [0.8, 1) and [1, 1.2] are **1 and 1**. The base gives **0 and 2**. The proposal gives **1 and 1**.

### Reproduce the paired experiment

After the [checkout steps above](#reproduce-the-d3-experiment), run from this folder in the same shell.

```sh
python3 domains.py "$work/base" "$work/proposal" --check
```

The script also checks the three-point example. In the sweep it keeps both extrema and moves the two outside probes from the original test **inside** by one floating-point step. This preserves the data range in automatic mode. Each mode runs 36,166 probes per revision. The two experiments share most of their inputs and should be reported separately. The results describe these boundary cases only.

## SciPy sample odds ratios

For the table `[[2n,n],[n,2n]]`, scaling by any positive integer preserves a sample odds ratio of 4. Swapping columns gives 1/4. The largest safe scale for the signed 64-bit product `4n²` is `floor(sqrt(2^63 − 1) / 2) = 1,518,500,249`. The next scale overflows, even though every input cell still fits.

I retested my [candidate patch and regression tests](https://github.com/andrsbv/six-state-boundary/tree/52b68e342898332d33f4065b68841068c70e5a26/experiments/upstream) on [this SciPy source revision](https://github.com/scipy/scipy/blob/8cd2341723de621f1f193c90504aab8f679f5f0b/scipy/stats/_odds_ratio.py). Python integer products avoid wraparound before division. All 18 direct and swapped cases returned the exact reference with the patch. Ten returned a negative statistic on the base. The upstream module's 105 existing tests passed in both runs. The two added cases failed before the patch and passed afterward. The [commit in my SciPy fork](https://github.com/andrsbv/scipy/commit/13e23d4394dc1a8c99e64d3a935b18be9d672181) applies the same patch to revision `c2927d3`. I reran the module tests and the 18 comparisons on those files. The change is available for human review and has not been submitted to SciPy.

### Reproduce the SciPy experiment

Use a separate Python 3.12 environment. These commands load the two specified Python modules against installed SciPy 1.17.1 and NumPy 2.4.6. They do not build all of SciPy or modify the installed package.

```sh
work=$(mktemp -d)
python3.12 -m venv "$work/env"
py="$work/env/bin/python"
"$py" -m pip install numpy==2.4.6 scipy==1.17.1
git clone --filter=blob:none --no-checkout https://github.com/scipy/scipy.git "$work/scipy"
git -C "$work/scipy" checkout 8cd2341723de621f1f193c90504aab8f679f5f0b -- scipy/stats/_odds_ratio.py scipy/stats/tests/test_odds_ratio.py
curl -fsSL https://raw.githubusercontent.com/andrsbv/six-state-boundary/52b68e342898332d33f4065b68841068c70e5a26/experiments/upstream/scipy-sample-odds.patch -o "$work/fix.patch"
cp "$work/scipy/scipy/stats/_odds_ratio.py" "$work/base.py"
git -C "$work/scipy" apply --check "$work/fix.patch"
git -C "$work/scipy" apply "$work/fix.patch"
"$py" odds.py "$work/base.py" "$work/scipy/scipy/stats/_odds_ratio.py" --check
```

The [CSV](odds.csv) includes the exact product, warning indicator, statistic on each revision and the mathematical reference. This test concerns the sample statistic only. It does not assess the conditional estimator or confidence intervals.
