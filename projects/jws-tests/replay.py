"""Compare Apple's JWS creator tests on two local snapshots, using the same wheel."""
import csv
from hashlib import sha256
from importlib.metadata import version
import os
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import ec
import jwt

TEST = "tests/test_jws_signature_creator.py"
REVISIONS = {
    "original": "7781b4aaba1536ac341136ff546e0f104310ca9b83e235573c49d2f72f408034",
    "proposed": "b6083d0a1ac78b3ebff87191b059c289ede35e5254dcb84328b51b97a45aef44",
}
COMMON = {
    "tests/util.py": "ee4226e027921e0dd8f0dd9c5d889c760ef87d64a8fb9ce7d3221cc644e6410a",
    "tests/resources/certs/testSigningKey.p8": "627530bdfcb37920963da37349f92fc08f4f972da2938dae5c2975cb99ffefac",
}


class Results(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.outcomes = {}

    def addSuccess(self, test):
        super().addSuccess(test)
        self.outcomes[test.id()] = "pass"

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.outcomes[test.id()] = type(err[1]).__name__

    def addError(self, test, err):
        super().addError(test, err)
        self.outcomes[test.id()] = type(err[1]).__name__


def exercise(case, control):
    encode = jwt.encode
    other = ec.generate_private_key(ec.SECP256R1())
    signed = set()
    results = Results()
    for test in unittest.defaultTestLoader.loadTestsFromTestCase(case):
        def intercept(payload, key, *args, **kwargs):
            signed.add(test.id())
            if control == "other_key":
                key = other
            elif control == "other_audience":
                payload = dict(payload, aud="local-test-audience")
            return encode(payload, key, *args, **kwargs)

        with patch.object(jwt, "encode", intercept):
            test.run(results)
    if len(results.outcomes) != 14 or len(signed) != 7:
        raise RuntimeError("unexpected test inventory")
    allowed = {"pass"}
    if control == "other_key":
        allowed.add("InvalidSignatureError")
    if control == "other_audience":
        allowed.update(("InvalidAudienceError", "AssertionError"))
    for name, result in results.outcomes.items():
        if result not in allowed or (name not in signed and result != "pass"):
            raise RuntimeError((control, name, result))
    return {name.split(".")[-1]: results.outcomes[name] for name in sorted(signed)}


def replay(folders):
    rows = []
    for (label, digest), folder in zip(REVISIONS.items(), folders, strict=True):
        # Stage only the pinned fixtures. Keep the installed library fixed.
        for path, expected in {TEST: digest, **COMMON}.items():
            data = (folder / path).read_bytes()
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"unexpected {label} input: {path}")
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_bytes(data)
        Path("tests/__init__.py").touch()
        case = runpy.run_path(TEST)["JWSSignatureCreatorTest"]
        valid, key, aud = [exercise(case, c) for c in ("unchanged", "other_key", "other_audience")]
        if not valid.keys() == key.keys() == aud.keys():
            raise RuntimeError("the controls exercised different tests")
        rows.extend((label, name, valid[name], key[name], aud[name]) for name in valid)
    return rows


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: python replay.py ORIGINAL_DIRECTORY PROPOSED_DIRECTORY")
    if version("app-store-server-library") != "4.0.0":
        raise SystemExit("install app-store-server-library==4.0.0")
    folders = [Path(p).resolve() for p in sys.argv[1:]]
    cwd = Path.cwd()
    with TemporaryDirectory() as work:
        os.chdir(work)
        sys.path.insert(0, work)
        try:
            rows = replay(folders)
        finally:
            sys.path.pop(0)
            os.chdir(cwd)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["tests", "case", "unchanged", "other_key", "other_audience"])
    writer.writerows(rows)


if __name__ == "__main__":
    main()
