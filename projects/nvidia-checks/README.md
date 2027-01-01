# Independent checks on NVIDIA open source projects

[CUDA-Q measurements](#cuda-q-benchmark-results) · [Try the TLS inputs](https://andrsbv.github.io/andrsbv/#nvidia) · [Swap the sites](https://andrsbv.github.io/andrsbv/#nvflare) · [Reproduction on NVFlare #6081](https://github.com/NVIDIA/NVFlare/issues/6081#issuecomment-8059488500)

## TLS options

Does the same setting mean the same thing to both connectors? I compared the [shared base](https://github.com/NVIDIA/auto-ontology/tree/6fd52f0a1b85e9a9842b9eb4d3eb76480536f51b) of two Auto-Ontology proposals by [ksaiharshavinay](https://github.com/ksaiharshavinay) with each proposal's own parser. Each cell counts results that match the proposed behavior.

| Connector and option | Absent or empty | Valid booleans | Invalid inputs rejected | Total |
| --- | ---: | ---: | ---: | ---: |
| ClickHouse `verify_ssl` at base | 2/2 | 40/40 | 0/5 | 42/47 |
| [ClickHouse #1207](https://github.com/NVIDIA/auto-ontology/pull/1207) at [e479875](https://github.com/ksaiharshavinay/auto-ontology/commit/e479875ce1c262daae5f72f5f73e306e851a5598) | 2/2 | 40/40 | 5/5 | 47/47 |
| HeavyDB `bin_cert_validate` at base | 2/2 | 27/40 | 0/5 | 29/47 |
| [HeavyDB #1213](https://github.com/NVIDIA/auto-ontology/pull/1213) at [bbd0949](https://github.com/ksaiharshavinay/auto-ontology/commit/bbd09493fe8c6b7c8461eb9bba645d2437daf60f) | 2/2 | 40/40 | 5/5 | 47/47 |

The 23 differences break down into 10 invalid inputs across the two connectors and 13 valid true values for HeavyDB. Ten of those 13 had surrounding spaces. The remaining three were `on`, `ON` and `On`. Omission and an empty value preserve each parser's own default. ClickHouse returns true and HeavyDB omits the option.

[The runner](tls_options.py) checks each file's SHA-256 digest, extracts the parser, constants and helper functions from its Python syntax tree, and executes those definitions locally. Each value is URL-encoded once. Strings in [tls.csv](tls.csv) use Python quotes to make spaces visible. Rejection requires a `ValueError` naming the option. The experiment covers parsing only. It does not load the registry, connect to a database or measure driver defaults or certificate validation during a handshake.

## NVFlare histograms

In [#6081](https://github.com/NVIDIA/NVFlare/issues/6081#issuecomment-8059488500), the two sites both report 0.25 and 0.75. Site B also reports negative infinity. The aggregate keeps all five observations, but the first row of the per-site DataFrame depends on which site comes first.

| Site order | Aggregate counts | Aggregate lower edges | Displayed lower edges |
| --- | --- | --- | --- |
| A then B | 3, 2 | −∞, 0.5 | 0, 0.5 |
| B then A | 3, 2 | −∞, 0.5 | −∞, 0.5 |

[The visualization](https://github.com/NVIDIA/NVFlare/blob/4a256b917b8fdcc14f34d96de84255262b0e4781/nvflare/app_opt/statistics/visualization/statistics_visualization.py#L106-L116) reads lower edges from the first series. [The aggregator](https://github.com/NVIDIA/NVFlare/blob/4a256b917b8fdcc14f34d96de84255262b0e4781/nvflare/app_common/statistics/numeric_stats.py#L164-L183) extends the outer edge when any site contributes an infinity.

[The experiment](edges.py) puts one midpoint in each of 2, 3, 5 or 8 bins on [0, 1]. Each site independently adds neither infinity, negative infinity, positive infinity or both. Running both site orders gives **64 pairs**. The first label changes in the 32 pairs where exactly one site reports negative infinity. The script checks every aggregate bin, its bounds, the frame shape and the two site columns against the inputs.

For these validated, nonempty grids, using the smallest first lower edge and keeping the other labels reproduced the aggregate index in all 128 runs. The [candidate column](edges.csv) records that local calculation. NVFlare itself was unchanged. This study covers two sites on a common fixed grid with synthetic values.

### What happens with positive infinity?

In the [follow-up on #6081](https://github.com/NVIDIA/NVFlare/issues/6081#issuecomment-8060180596), I replaced B's negative infinity with positive infinity. The aggregate has two bins with counts `[2, 3]`. Grouping by the reported endpoints creates separate keys for `(0.5, 1.0)` and `(0.5, inf)`. That gives three rows with counts `[2, 1, 2]`. The total is still five, so checking only the total misses the split.

I tried three ways of matching bins by their endpoints. Each row below counts configurations where the entire ordered count vector matched the aggregate in **both** site orders.

| Endpoints used for matching | Matches | Column in [edges.csv](edges.csv) |
| --- | ---: | --- |
| Reported endpoints | 16/64 | `raw_key_counts` |
| Replace −∞ with the configured lower bound | 32/64 | `lower_key_counts` |
| Replace both infinities with their respective configured bounds | 64/64 | `grid_key_counts` |

The three alternatives run locally after NVFlare validates a shared grid. The bounds used for matching are separate from the labels shown to readers. For example, a first bin can match the grid at 0 while still displaying −∞.

The runner also checks each site's values in `sample_count` and `percent` mode. After aligning the first label and sorting columns, it compares the two frames exactly in each mode. This test assumes a common grid and nonempty series. It does not establish how to combine histograms with different interior boundaries.

## Reproduce

Run from this directory with Python 3.12. To check the stored results offline, run `python ../../scripts/nvidia_previews.py`. It checks the expected inputs, count vectors, labels and paired comparisons using only the standard library.

To generate new CSVs, [prepare.py](prepare.py) fetches the selected source files at fixed commits from GitHub and checks each digest before writing it. Each destination must be new. Network access is needed for source preparation and dependency installation only.

```sh
work=$(mktemp -d)
python3.12 -m venv "$work/env"
. "$work/env/bin/activate"

python prepare.py tls "$work/tls"
python tls_options.py "$work/tls" > "$work/tls.csv"
diff -u tls.csv "$work/tls.csv"

python -m pip install nvflare==2.9.2 numpy==2.3.5 pandas==2.2.3 ipython==9.19.1
python prepare.py nvflare "$work/overlay"
PYTHONPATH="$work/overlay" python edges.py > "$work/edges.csv"
diff -u edges.csv "$work/edges.csv"
```

The NVFlare run uses six statistics, visualization and supporting modules from [4a256b9](https://github.com/NVIDIA/NVFlare/commit/4a256b917b8fdcc14f34d96de84255262b0e4781) in a temporary copy of the 2.9.2 wheel. The remaining imports come from that wheel. This is a focused replay of the histogram path. It uses no GPU, federated server or client data.

## NVFlare PR 6135

After [Eruditi opened the visualization PR](https://github.com/NVIDIA/NVFlare/pull/6135), I ran the same inputs on the [base](https://github.com/NVIDIA/NVFlare/commit/4dbb72f9e97589a2870b662a725bcb122179b86b) and [proposed change](https://github.com/Eruditi/NVFlare/commit/8613d07bcf8edd56631826cb3218e3b609a043e6). Among the six modules used here, only the visualization code differs between these two snapshots. I also ran the PR's [test module](https://github.com/Eruditi/NVFlare/blob/8613d07bcf8edd56631826cb3218e3b609a043e6/tests/unit_test/app_opt/statistics/visualization/statistics_visualization_test.py) against both.

| Measurement | Base `4dbb72f` | Proposal `8613d07` |
| --- | ---: | ---: |
| Site swaps that changed the first label | 32/64 | 0/64 |
| Displayed first labels matching the aggregate | 96/128 | 128/128 |
| Visualization tests passed | 5/10 | 10/10 |

The first two rows use the label returned by NVFlare **before** any local adjustment. The count vectors stayed identical throughout. The browser demo preserves the original behavior so readers can see the problem. These results cover the pinned snapshots and this test module only.

Continue in the environment above. The base CSV should match the original replay byte for byte. The comparison below allows only one field to change and checks its expected value on every row.

```sh
python prepare.py 6135-base "$work/base"
python prepare.py 6135-head "$work/pr"
PYTHONPATH="$work/base" python edges.py > "$work/base.csv"
diff -u edges.csv "$work/base.csv"
PYTHONPATH="$work/pr" python edges.py > "$work/pr.csv"
python - "$work/pr.csv" <<'PY'
import csv
import sys
with open("edges.csv", encoding="ascii") as f:
    before = list(csv.DictReader(f))
with open(sys.argv[1], encoding="ascii") as f:
    after = list(csv.DictReader(f))
assert len(before) == len(after) == 128
for old, new in zip(before, after, strict=True):
    assert new == {**old, "display_first": old["aggregate_first"]}
for rows in (before, after):
    pairs = zip(rows[::2], rows[1::2], strict=True)
    print(sum(a["display_first"] != b["display_first"] for a, b in pairs), "of 64 pairs changed")
PY
```

To reproduce the test counts, run these commands separately. The first pytest run has five expected failures.

```sh
python -m pip install pytest
tests="$work/pr/tests/unit_test/app_opt/statistics/visualization/statistics_visualization_test.py"
PYTHONPATH="$work/base" python -m pytest -q "$tests"
PYTHONPATH="$work/pr" python -m pytest -q "$tests"
```

## CUDA-Q benchmark results

[Issue #233](https://github.com/NVIDIA/cuQuantum/issues/233) reports missing samples from a distributed run. Can the same behavior be seen without a GPU? I ran the [unmodified CUDA-Q backend](https://github.com/NVIDIA/cuQuantum/blob/5caba3a80881b64a03976e6cd7d379044ec9f446/benchmarks/nv_quantum_benchmarks/backends/backend_cudaq.py#L88-L107) on two simulated qubits with `qpp-cpu`.

All 24 calls returned `{"results": null, "post_results": null, "run_data": {}}`. Immediately before each return, the local variable for the selected mode held a value. Here are the [observations](cudaq_results.json), rounded for display. Each circuit ran twice in each of three modes. Each sampling call requested 1,024 shots.

| Circuit starting at 00 | Counts, first run | Counts, second run | ⟨ZZ⟩ | Amplitude at 00 |
| --- | --- | --- | ---: | ---: |
| X on q0 | 10 × 1,024 | 10 × 1,024 | −1 | 0 |
| X on q1 | 01 × 1,024 | 01 × 1,024 | −1 | 0 |
| H on q0, then CX from q0 to q1 | 00 × 510, 11 × 514 | 00 × 514, 11 × 510 | 1 | 1/√2 |
| H, S, H on q0 | 00 × 497, 10 × 527 | 00 × 506, 10 × 518 | 0 | (1+i)/2 |

The first two circuits make a bit-order reversal visible. The Bell state alone would miss it. The last circuit checks whether both components of a complex amplitude survive serialization. The two Bell histograms also show why it matters which repetition gets saved. The [runner](https://github.com/NVIDIA/cuQuantum/blob/5caba3a80881b64a03976e6cd7d379044ec9f446/benchmarks/nv_quantum_benchmarks/run_interface.py#L217-L249) calls the backend once per timed repeat and forwards `post_results` to post-processing. Combining the two histograms would double the apparent shot count for a single repeat.

### Reproduce the CPU check

I used Linux x86-64, Python 3.12, CUDA-Q 0.15.1 and NumPy 2.3.5. From this directory, in a fresh virtual environment, run

```sh
python -m pip install numpy==2.3.5
python -m pip install --only-binary=:all: --no-deps cuda-quantum-cu12==0.15.1
work=$(mktemp -d)
git -C "$work" init -q
git -C "$work" fetch -q --depth=1 https://github.com/NVIDIA/cuQuantum.git 5caba3a80881b64a03976e6cd7d379044ec9f446
git -C "$work" checkout -q FETCH_HEAD -- benchmarks/nv_quantum_benchmarks
python cudaq_results.py "$work" > measured.json
```

The [script](cudaq_results.py) checks the three source file hashes and imports only the CPU backend and its dependencies. A Python return hook records `samples`, `exp` or `amp` in the specific `Cudaq.run` frame. The script checks the observed outcomes, total shots and analytic values. Exact random counts can vary. It leaves the backend's seed at 123 and restores the previous hook after each call.

This isolates the return value on CPU. I didn't exercise the CLI, MPI, GPU execution or file saving. The hook affects timings, so these observations support no performance claim.
