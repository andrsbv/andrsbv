"""Test what a PKCS#8 export changes. Only the pinned, public test keys are accepted."""
import argparse
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import BUILD, ROOT, SIGNATURE_BYTES, TOOLS, compare, encapsulations, report, signatures
from vectors import ALGORITHMS, read_vectors

BORING = "boringssl"
WRITERS = ("original", "openssl-default", "node-pkcs8", "openssl-seed-only")
FORMS = ("Seed", "Both", "Expanded")


def encode(writer, algorithm, form, der):
    if writer == "original":
        return der
    if writer == "node-pkcs8":
        cmd = ["node", ROOT / "reencode.cjs"]
    elif writer in ("openssl-default", "openssl-seed-only"):
        cmd = ["openssl", "pkey", "-inform", "DER", "-outform", "DER", "-provider", "default"]
        if writer == "openssl-seed-only":
            family = "ml-dsa" if algorithm in SIGNATURE_BYTES else "ml-kem"
            cmd += ["-provparam", family + ".output_formats=seed-only"]
    else:
        raise ValueError(f"Unknown exporter {writer}")
    try:
        return subprocess.run(cmd, input=der, capture_output=True, check=True, timeout=15).stdout
    except subprocess.CalledProcessError as e:
        # An expanded-only key has no seed to emit. Only accept the observed
        # no-format diagnostic, never a timeout, crash or partial output.
        if (writer == "openssl-seed-only" and form == "Expanded" and e.returncode == 1
                and not e.stdout and b"no matching enabled ML-" in e.stderr
                and b"private key output formats" in e.stderr):
            return None
        raise


def classify(der, examples):
    # A match is over the complete DER encoding, including its algorithm.
    for form, candidate in examples.items():
        if candidate == der:
            return form
    raise ValueError("Export did not match a pinned encoding for this algorithm")


def import_boringssl(path, expected):
    try:
        return compare(BORING, path, expected)
    except subprocess.CalledProcessError as e:
        if (path.name.endswith(("Both", "Expanded")) and e.returncode == 1
                and not e.stdout and b":PRIVATE_KEY_WAS_NOT_SEED:" in e.stderr):
            return "seed required"
        raise


def roundtrips(folder, vectors):
    yield ("algorithm", "input", "writer", "output", "bytes", "openssl", "aws-lc", "boringssl")
    for alg in ALGORITHMS:
        examples = {form: vectors[alg + form] for form in FORMS if alg + form in vectors}
        expected = vectors[alg + "Public"]
        # Use the same public key for all paths. It must also parse in BoringSSL.
        public = folder / (alg + "Public")
        public.write_bytes(expected)
        import_boringssl(public, expected)
        accepted = set()
        for form, original in examples.items():
            for writer in WRITERS:
                der = encode(writer, alg, form, original)
                if der is None:
                    yield (alg, form, writer, "no output", "", "", "", "")
                    continue
                output = classify(der, examples)
                path = folder / (alg + output)
                path.write_bytes(der)
                # All three native readers receive precisely the same exported bytes.
                openssl = compare("openssl", path, expected)
                aws = compare("aws-lc", path, expected)
                google = import_boringssl(path, expected)
                if writer != "original" and google == "match" and aws == "match":
                    accepted.add(der)
                yield (alg, form, writer, output, len(der), openssl, aws, google)
        # Group byte-identical files before exercising signature/KEM operations.
        if accepted != {examples["Seed"]}:
            raise ValueError(f"Unexpected common encodings for {alg}")
        (folder / (alg + "Seed")).write_bytes(accepted.pop())


def operations(folder):
    yield ("algorithm", "sender", "receiver", "private_form", "message_bytes", "passed")
    for alg in ALGORITHMS:
        test = signatures if alg in SIGNATURE_BYTES else encapsulations
        for peer in TOOLS:
            yield from test(folder, alg, BORING, peer)
            yield from test(folder, alg, peer, BORING)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    vectors = read_vectors(args.fixture)
    for tool in (*TOOLS, BORING):
        print(subprocess.check_output([BUILD / tool, "version"], text=True).strip())
    print(subprocess.check_output(["openssl", "version"], text=True).strip())
    print(subprocess.check_output(
        ["node", "-p", "'Node '+process.version+' / OpenSSL '+process.versions.openssl"],
        text=True).strip())
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        paths = list(roundtrips(folder, vectors))
        report("roundtrips.csv", paths, args.check)
        print("BoringSSL", dict(Counter(r[-1] or "no output" for r in paths[1:])))
        rows = list(operations(folder))
        report("boringssl.csv", rows, args.check)
        counts = Counter()
        for alg, _, _, form, _, n in rows[1:]:
            counts[("ML-DSA" if alg in SIGNATURE_BYTES else "ML-KEM", form)] += n
        print(dict(counts))


if __name__ == "__main__":
    main()
