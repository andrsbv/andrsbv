"""Issue local certificates with CFSSL, then compare four X.509 readers."""

import argparse
import csv
import io
import itertools
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
CFSSL = "3707cb7fa97cfe973047c9b9250ae995a04bc586"
CT = "a528422f92d835eb430e5ca70f0a4de3357b28f2"
ALGORITHMS = ("ecdsa", "mldsa44", "mldsa65", "mldsa87")
ROUNDS = 5
GO126 = os.environ.get("GO126", "go1.26.6")


def run(*cmd, cwd=HERE, data=None, **env):
    return subprocess.run(
        cmd, input=data, stdout=subprocess.PIPE, cwd=cwd, check=True,
        env={**os.environ, "GOTOOLCHAIN": "local", "GOWORK": "off", **env},
    ).stdout


def require_source(path, sha):
    if run("git", "rev-parse", "HEAD", cwd=path).decode().strip() != sha:
        raise ValueError(f"{path}: expected {sha}")
    if run("git", "status", "--porcelain", "--untracked-files=all", cwd=path):
        raise ValueError(f"{path}: use a clean checkout")


def build_readers(tmp, ct):
    readers = {}
    for compiler, name in (("go", "go1.27.5"), (GO126, "go1.26.6")):
        if run(compiler, "env", "GOVERSION").decode().strip() != name:
            raise RuntimeError(f"{compiler}: expected {name}")
        readers[name] = tmp / name
        run(compiler, "build", "-o", readers[name], HERE / "verify.go", cwd=tmp)
    # Keep the same API calls and options for CT's fork of crypto/x509.
    source = (HERE / "verify.go").read_text()
    if source.count('"crypto/x509"') != 1:
        raise RuntimeError("cannot identify x509 import")
    ct_reader = tmp / "ct.go"
    ct_reader.write_text(source.replace('"crypto/x509"', '"github.com/google/certificate-transparency-go/x509"'))
    readers["ct-go"] = tmp / "ct-go"
    run("go", "build", "-mod=readonly", "-o", readers["ct-go"], ct_reader, cwd=ct)
    return readers


def issue(tmp, cfssl):
    target = cfssl / "cmd/multirootca/issue_test.go"
    if target.exists():
        raise RuntimeError(f"{target} already exists")
    overlay = tmp / "overlay.json"
    overlay.write_text(json.dumps({"Replace": {str(target): str(HERE / "issue_test.go")}}))
    # Run the real config loader and authsign handler without writing into CFSSL.
    try:
        run("go", "test", "-mod=vendor", "-overlay", overlay, "-count=1",
            "-run", "^TestIssuerMatrix$", "./cmd/multirootca", cwd=cfssl, MATRIX_OUT=str(tmp))
    except subprocess.CalledProcessError as exc:
        # Keep HTTP diagnostics out of the replay log.
        raise RuntimeError("CFSSL issuance failed. Check the pinned source and Go version.") from exc
    if len(list(tmp.glob("*/*-*.pem"))) != ROUNDS * len(ALGORITHMS) ** 2:
        raise RuntimeError("incomplete certificate set")


def openssl(root, leaf, original):
    # Require both positive controls to succeed. A tool error must stop the run.
    run("openssl", "verify", "-no-CApath", "-no-CAstore", "-CAfile", root,
        "-purpose", "sslserver", "-verify_hostname", "leaf.example.test", leaf)
    public = run("openssl", "x509", "-in", leaf, "-noout", "-pubkey")
    encoded = run("openssl", "pkey", "-pubin", "-outform", "DER", data=public)
    if encoded != original.read_bytes():
        raise ValueError(f"OpenSSL public key mismatch for {leaf.name}")
    return {"key": True, "path": True}


def measure(tmp, readers):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["issuer", "subject", "reader", "trials", "path_ok", "key_ok", "both_ok"])
    for issuer, subject in itertools.product(ALGORITHMS, repeat=2):
        cells = {name: [] for name in [*readers, "openssl3.5.10"]}
        for i in range(1, ROUNDS + 1):
            folder = tmp / str(i)
            args = folder / f"{issuer}.pem", folder / f"{issuer}-{subject}.pem", folder / f"{subject}.spki"
            for name, binary in readers.items():
                result = json.loads(run(binary, *args))
                if set(result) != {"key", "path"} or any(type(v) is not bool for v in result.values()):
                    raise ValueError(f"unexpected response from {name}")
                if (name == "go1.27.5" or issuer == subject == "ecdsa") and not all(result.values()):
                    raise ValueError(f"control failed for {name}, {issuer}, {subject}")
                cells[name].append(result)
            cells["openssl3.5.10"].append(openssl(*args))
        for name, trials in cells.items():
            writer.writerow([issuer, subject, name, len(trials), sum(t["path"] for t in trials),
                             sum(t["key"] for t in trials), sum(t["key"] and t["path"] for t in trials)])
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cfssl", type=Path)
    parser.add_argument("ct", type=Path)
    parser.add_argument("--write", action="store_true", help="replace results.csv after a complete run")
    args = parser.parse_args()
    cfssl, ct = args.cfssl.resolve(), args.ct.resolve()
    require_source(cfssl, CFSSL)
    require_source(ct, CT)
    if run("openssl", "version").split()[:2] != [b"OpenSSL", b"3.5.10"]:
        raise RuntimeError("expected OpenSSL 3.5.10")
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work).resolve()
        readers = build_readers(tmp, ct)
        issue(tmp, cfssl)
        result = measure(tmp, readers)
    path = HERE / "results.csv"
    if args.write:
        path.write_bytes(result.encode("ascii"))
    if path.read_bytes() != result.encode("ascii"):
        raise SystemExit("results differ from results.csv")
    print("80 certificates, 320 reader observations. All cells match results.csv.")


if __name__ == "__main__":
    main()
