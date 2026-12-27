"""Compare public-key encodings and run cross-library operations on public test vectors."""

import argparse
import csv
import hashlib
import hmac
import subprocess
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

from vectors import ALGORITHMS, read_vectors

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
TOOLS = ("openssl", "aws-lc", "go")
SIGNATURE_BYTES = {"mldsa65": 3309, "mldsa87": 4627}
CIPHERTEXT_BYTES = {"mlkem768": 1088, "mlkem1024": 1568}
MESSAGE_SIZES = (0, 1, 64, 4096)
REPEATS = 5
KEM_TRIALS = 20
DIGEST_BYTES = hashlib.sha256().digest_size


def run(tool, operation, key, message=None, *, data=b""):
    cmd = [BUILD / tool, operation, key]
    if tool == "go":
        cmd.append(key.name[:5])  # mldsa or mlkem
    if message is not None:
        cmd.append(message)
    return subprocess.run(cmd, input=data, capture_output=True, check=True, timeout=15).stdout


def compare(tool, key, expected):
    if tool == "go" and not key.name.endswith(("Seed", "Public")):
        return "not tested"
    operation = "public" if key.name.endswith("Public") else "derive"
    try:
        encoded = run(tool, operation, key)
    except subprocess.CalledProcessError as error:
        # Only classify the specific observations from AWS-LC 5.15.0.
        # A crash, a different error or a partial output fails the run.
        if tool != "aws-lc" or error.returncode != 1 or error.stdout:
            raise
        if key.name in ("mlkem768Both", "mlkem1024Both") and b":DECODE_ERROR:" in error.stderr:
            return "decode error"
        if (
            key.name == "mlkem768Expanded"
            and b":OPERATION_NOT_SUPPORTED_FOR_THIS_KEYTYPE:" in error.stderr
        ):
            return "SPKI export unavailable"
        raise
    if encoded != expected:
        raise ValueError(f"{tool} returned different SPKI bytes for {key.name}")
    return "match"


def formats(folder, vectors):
    yield ("fixture", "input_bytes", "expected_spki_bytes", *TOOLS)
    for name, der in vectors.items():
        alg = next(a for a in ALGORITHMS if name.startswith(a))
        expected = vectors[alg + "Public"]
        yield (name, len(der), len(expected), *(compare(t, folder / name, expected) for t in TOOLS))


def signatures(folder, alg, sender, receiver):
    message = folder / "message"
    for size in MESSAGE_SIZES:
        for i in range(REPEATS):
            message.write_bytes(bytes((j + i) % 256 for j in range(size)))
            sig = run(sender, "sign", folder / (alg + "Seed"), message)
            if len(sig) != SIGNATURE_BYTES[alg]:
                raise ValueError(f"{sender} returned an unexpected {alg} signature size")
            run(receiver, "verify", folder / (alg + "Public"), message, data=sig)
        yield (alg, sender, receiver, "Seed", size, REPEATS)


def encapsulations(folder, alg, sender, receiver):
    forms = ["Seed"]
    if alg == "mlkem768" and receiver == "aws-lc":
        # Decapsulate the same ciphertext again to isolate the private-key encoding.
        forms.append("Expanded")
    for _ in range(KEM_TRIALS):
        packet = run(sender, "encap", folder / (alg + "Public"))
        if len(packet) != DIGEST_BYTES + CIPHERTEXT_BYTES[alg]:
            raise ValueError(f"{sender} returned an unexpected {alg} packet size")
        digest, ciphertext = packet[:DIGEST_BYTES], packet[DIGEST_BYTES:]
        for form in forms:
            result = run(receiver, "decap", folder / (alg + form), data=ciphertext)
            if not hmac.compare_digest(result, digest):
                raise ValueError(f"{alg}{form} secret mismatch from {sender} to {receiver}")
    for form in forms:
        yield (alg, sender, receiver, form, "", KEM_TRIALS)


def exchanges(folder):
    yield ("algorithm", "sender", "receiver", "private_form", "message_bytes", "passed")
    for alg in ALGORITHMS:
        test = signatures if alg in SIGNATURE_BYTES else encapsulations
        for sender, receiver in permutations(TOOLS, 2):
            yield from test(folder, alg, sender, receiver)


def report(filename, rows, check):
    target = BUILD / filename
    with target.open("w", newline="", encoding="utf-8") as stream:
        csv.writer(stream, lineterminator="\n").writerows(rows)
    print(f"Wrote build/{filename}")
    if check and target.read_bytes() != (ROOT / filename).read_bytes():
        raise SystemExit(f"Results differ. Compare {filename} with build/{filename}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--check", action="store_true", help="compare results with both recorded CSVs")
    args = parser.parse_args()
    vectors = read_vectors(args.fixture)
    for tool in TOOLS:
        print(subprocess.check_output([BUILD / tool, "version"], text=True).strip())
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name, der in vectors.items():
            (folder / name).write_bytes(der)
        report("formats.csv", list(formats(folder, vectors)), args.check)
        rows = list(exchanges(folder))
        report("exchanges.csv", rows, args.check)
        for kind, algorithms in (("ML-DSA", SIGNATURE_BYTES), ("ML-KEM", CIPHERTEXT_BYTES)):
            for form in ("Seed", "Expanded"):
                count = sum(r[-1] for r in rows[1:] if r[0] in algorithms and r[3] == form)
                if count:
                    print(f"{kind} ({form}): {count} passed")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        if error.stderr:
            print(error.stderr.decode(errors="replace").strip())
        raise
