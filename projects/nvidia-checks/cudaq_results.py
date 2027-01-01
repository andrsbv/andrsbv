"""Compare CUDA-Q's computed values with the unmodified benchmark's return value."""

import argparse
import cmath
import hashlib
import json
import os
import sys
import types
from pathlib import Path

os.environ["CUDAQ_DEFAULT_SIMULATOR"] = "qpp-cpu"
os.environ["OMP_NUM_THREADS"] = "1"

import cudaq

PIN = "5caba3a80881b64a03976e6cd7d379044ec9f446"
SOURCES = {
    "constants.py": "9d1cb578fa0b1453b0c2cfa4d3c96bd4e042037f514ea68e2f5d5084262fd973",
    "backends/backend.py": "ecccb6371fc882956ecf8a699615f38c308e18f5d97613da57cb0e924c3bde20",
    "backends/backend_cudaq.py": "235be0fab9c3302f3999ac94995d911a157b6ac2801de9b82bdeb4b3f7e4a4f4",
}
SHOTS = 1024
# Expected support, expectation of ZZ and amplitude of |00>.
CASES = {
    "x0": ({"10"}, -1, 0),
    "x1": ({"01"}, -1, 0),
    "bell": ({"00", "11"}, 1, 2**-0.5),
    "hsh0": ({"00", "10"}, 0, (1 + 1j) / 2),
}


def load_backend(root):
    source = root / "benchmarks/nv_quantum_benchmarks"
    for path, digest in SOURCES.items():
        if hashlib.sha256((source / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Expected {path} from NVIDIA/cuQuantum at {PIN}")
    # Skip the plugin registry, which imports unrelated GPU backends.
    for name, directory in [("bench", source), ("bench.backends", source / "backends")]:
        package = types.ModuleType(name)
        package.__path__ = [str(directory.resolve())]
        sys.modules[name] = package
    from bench.backends.backend_cudaq import CudaqCpu

    return CudaqCpu(ngpus=0, ncpu_threads=1, precision="double", nqubits=2)


def circuit(name):
    kernel = cudaq.make_kernel()
    q = kernel.qalloc(2)
    if name == "bell":
        kernel.h(q[0])
        kernel.cx(q[0], q[1])
    elif name == "hsh0":
        kernel.h(q[0])
        kernel.s(q[0])
        kernel.h(q[0])
    else:
        kernel.x(q[int(name[1])])
    return kernel


def measure(backend, kernel, mode, variable):
    backend.preprocess_circuit(kernel, compute_mode=mode, pauli="ZZ")
    observed = []
    code = backend.run.__func__.__code__

    def capture(frame, event, result):
        if event == "return" and frame.f_code is code and result is not None:
            value = frame.f_locals[variable]
            if mode == "sampling":
                value = dict(value.items())
            elif mode == "amplitude":
                value = [float(value.real), float(value.imag)]
            else:
                value = float(value)
            observed.append(value)

    previous = sys.getprofile()
    try:
        sys.setprofile(capture)
        returned = backend.run(kernel, nshots=SHOTS)
    finally:
        sys.setprofile(previous)
    if len(observed) != 1:
        raise ValueError(f"Expected one {mode} result")
    if returned != {"results": None, "post_results": None, "run_data": {}}:
        raise ValueError(f"Return contract changed for {mode}. Inspect the new result.")
    return observed[0], returned


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cuquantum", type=Path, help="Pinned NVIDIA/cuQuantum checkout")
    args = parser.parse_args()
    backend = load_backend(args.cuquantum)
    if cudaq.get_target().name != "qpp-cpu":
        raise RuntimeError("Expected qpp-cpu")
    runs = []
    for name, (support, zz, amplitude) in CASES.items():
        kernel = circuit(name)
        for repeat in (1, 2):
            counts, returned = measure(backend, kernel, "sampling", "samples")
            expectation, _ = measure(backend, kernel, "expectation", "exp")
            amp, _ = measure(backend, kernel, "amplitude", "amp")
            if set(counts) != support or sum(counts.values()) != SHOTS:
                raise ValueError(f"Unexpected outcomes for {name}: {counts}")
            if not cmath.isclose(expectation, zz, abs_tol=1e-12):
                raise ValueError(f"Unexpected ZZ expectation for {name}")
            if not cmath.isclose(complex(*amp), amplitude, abs_tol=1e-12):
                raise ValueError(f"Unexpected |00> amplitude for {name}")
            runs.append(
                {
                    "circuit": name,
                    "repeat": repeat,
                    "counts": counts,
                    "expectation_ZZ": expectation,
                    "amplitude_00": amp,
                }
            )
    print(
        json.dumps(
            {
                "cuquantum": PIN,
                "cudaq": cudaq.__version__,
                "target": "qpp-cpu",
                "shots_per_sample": SHOTS,
                "returned_by_each_call": returned,
                "computed": runs,
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
