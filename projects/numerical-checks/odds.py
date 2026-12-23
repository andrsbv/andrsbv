"""Replay the large-count sample statistic against two pinned SciPy source files."""
import argparse
import csv
import hashlib
import importlib.util
import io
import math
import warnings
from pathlib import Path

import numpy as np
import scipy.stats  # load the installed dependencies before the isolated modules

BLOBS = ("110c09156416dbed8ebf83e29b8bcdc8d0a1c16d", "b1f31a32d595065cb9126cd787101c3ea3a3b3c6")
LAST_SAFE = math.isqrt(2**63 - 1) // 2


def load(path, blob):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != blob:
        raise ValueError(f"unexpected source file {path}")
    spec = importlib.util.spec_from_file_location("scipy.stats._sample_audit", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.odds_ratio


def rows(base, patch):
    for n in (1, 1_000_000_000, LAST_SAFE - 1, LAST_SAFE, LAST_SAFE + 1, LAST_SAFE + 2,
              1_600_000_000, 1_750_000_000, 2_000_000_000):
        for reversed_columns in (False, True):
            a = np.array([[2*n, n], [n, 2*n]], dtype=np.int64)
            if reversed_columns:
                a = a[:, ::-1]
            expected = 0.25 if reversed_columns else 4.0
            with warnings.catch_warnings(record=True) as notes, np.errstate(over="warn"):
                warnings.simplefilter("always")
                before = float(base(a, kind="sample").statistic)
            overflow = any("overflow" in str(note.message) for note in notes)
            with np.errstate(over="raise"):
                after = float(patch(a, kind="sample").statistic)
            if after != expected or overflow != (n > LAST_SAFE) or (before < 0) != overflow:
                raise ValueError(f"unexpected result for {n}, reversed={reversed_columns}")
            yield dict(n=n, swapped=int(reversed_columns), product=4*n*n,
                       overflow=int(overflow), base=before, patched=after, exact=expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("patched", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    results = list(rows(load(args.base, BLOBS[0]), load(args.patched, BLOBS[1])))
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=results[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
    target = Path(__file__).with_name("odds.csv")
    if args.check:
        if target.read_text(encoding="ascii") != output.getvalue():
            raise SystemExit("results changed")
    else:
        target.write_bytes(output.getvalue().encode("ascii"))
    print("SciPy", scipy.__version__,
          "NumPy", np.__version__, "trials", len(results), "last safe n", LAST_SAFE)


if __name__ == "__main__":
    main()
