"""Validate a complete QUIC run and summarize five-round cells for the portfolio."""

import argparse
import csv
from itertools import product
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parents[1] / "projects/quic-ml-dsa/results.csv"
ALG = ("P-256", "ML-DSA-44", "ML-DSA-65", "ML-DSA-87")
PATHS = ("direct", "intermediate")
GROUPS = ("X25519", "X25519MLKEM768")
SIZES = (1200, 1280)
RTTS = (20, 80)
ROUNDS = range(1, 6)


def read_run(path):
    records = {}
    with path.open(encoding="ascii", newline="") as f:
        for row in csv.DictReader(f):
            key = (row["issuer"], row["leaf"], row["chain"], row["group"],
                   int(row["initial_size"]), int(row["rtt_ms"]), int(row["round"]))
            if key in records:
                raise ValueError(f"duplicate trial {key}")
            der, sig, elapsed = (int(row[k]) for k in ("der_bytes", "signature_bytes", "dial_us"))
            if der <= 0 or sig <= 0 or elapsed < 1000 * key[5]:
                raise ValueError(f"invalid trial {key}")
            records[key] = (der, sig, elapsed)
    expected = set(product(ALG, ALG, PATHS, GROUPS, SIZES, RTTS, ROUNDS))
    if records.keys() != expected:
        raise ValueError("expected five observations in each of 256 configurations")
    # Within each round the same certificate is reused in all eight network settings.
    for ca, leaf, chain, i in product(ALG, ALG, PATHS, ROUNDS):
        sizes = {records[ca, leaf, chain, g, s, r, i][0] for g, s, r in product(GROUPS, SIZES, RTTS)}
        if len(sizes) != 1:
            raise ValueError(f"certificate size changed in round {i} for {ca}/{leaf}/{chain}")
    return records


def cases():
    records = read_run(DATA)
    out = {}
    for ca, leaf, group, rtt in product(ALG, ALG, GROUPS, RTTS):
        paths = []
        for chain in PATHS:
            trials = [[records[ca, leaf, chain, group, size, rtt, i] for i in ROUNDS] for size in SIZES]
            der, signature, _ = zip(*(trial for batch in trials for trial in batch))
            times = [median(row[2] for row in batch) for batch in trials]
            paths.append([min(der), max(der), min(signature), max(signature), *times])
        out[f"{ca}/{leaf}/{group}/{rtt}"] = paths
    return out


def classify(path):
    return {k: elapsed == k[5] * 1000 for k, (_, _, elapsed) in read_run(path).items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="*")
    args = parser.parse_args()
    reference = classify(DATA)
    print(f"Recorded {len(reference)} handshakes. {sum(reference.values())} finished in one RTT.")
    for path in args.runs:
        other = classify(path)
        changes = sum(other[k] != v for k, v in reference.items())
        if changes:
            raise SystemExit(f"{path}: {changes} trials changed one-RTT classification")
        print(f"{path}: all {len(reference)} one-RTT classifications matched")
