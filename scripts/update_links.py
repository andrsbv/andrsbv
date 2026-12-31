
"""Refresh portfolio URLs after rebuilding the local demos or preview figures."""

import argparse
import base64
import csv
import json
from hashlib import sha256
from pathlib import Path
import re

from nvidia_previews import connector_cases, histogram_pair
from profile_figure import draw
from quic_preview import cases as quic_cases
from ssm_preview import sync as sync_ssm, zuul_cases

ROOT = Path(__file__).resolve().parents[1]
LINKS = re.compile(r'(src|href)="((?:assets|demos|projects)/[^"?]+\.(?:svg|html))(?:\?v=[a-f0-9]+)?"')


def stamp(match):
    attribute, filename = match.groups()
    version = sha256((ROOT / filename).read_bytes()).hexdigest()[:10]
    return f'{attribute}="{filename}?v={version}"'


def key_cases():
    """Derive each export comparison from the committed DER measurements."""
    root = ROOT / "projects/pq-key-interop"
    with (root / "formats.csv").open(encoding="ascii") as f:
        sizes = {row["fixture"]: int(row["input_bytes"]) for row in csv.DictReader(f)}
    with (root / "roundtrips.csv").open(encoding="ascii") as f:
        rows = list(csv.DictReader(f))
    paths = {(r["algorithm"], r["input"], r["writer"]): r for r in rows}
    assert len(rows) == len(paths) == 40
    cases = {}
    for algorithm in ("mlkem768", "mlkem1024", "mldsa65", "mldsa87"):
        forms = {}
        for form in ("Seed", "Both", "Expanded"):
            if algorithm + form not in sizes:
                continue
            outputs = []
            for writer in ("original", "openssl-default", "node-pkcs8", "openssl-seed-only"):
                row = paths[algorithm, form, writer]
                output = row["output"]
                size = int(row["bytes"]) if row["bytes"] else None
                readers = [row[r] for r in ("boringssl", "aws-lc", "openssl")]
                if form == "Expanded" and writer == "openssl-seed-only":
                    assert output == "no output" and size is None and readers == [""] * 3
                else:
                    assert size == sizes[algorithm + output]
                    assert output == (form if writer == "original" or form == "Expanded" else
                                      "Both" if writer == "openssl-default" else "Seed")
                    assert readers[0] == ("match" if output == "Seed" else "seed required")
                    assert readers[1] in ("match", "decode error", "SPKI export unavailable")
                    assert readers[2] == "match"
                outputs.append([output, size, *readers])
            forms[form] = outputs
        cases[algorithm] = forms
    return cases


def jwt_cases():
    """Group the two Vite modes and preserve unsupported imports as missing."""
    with (ROOT / "projects/jwt-browser/results.csv").open(encoding="ascii") as f:
        rows = list(csv.DictReader(f))
    versions = ("143.0.7499.0", "158.0.8127.0")
    cases = {}
    for algorithm in ("Ed25519", "ML-DSA-44", "ML-DSA-65", "ML-DSA-87"):
        cases[algorithm] = []
        for version in versions:
            pair = [r for r in rows if r["chromium"] == version and r["algorithm"] == algorithm]
            assert sorted(r["mode"] for r in pair) == ["dev", "preview"]
            for r in pair:
                n, yes, pending = (int(r[k]) for k in ("trials", "verified", "unsupported"))
                assert n == 5 and yes + pending == n and min(yes, pending) >= 0
            available = sum(int(r["verified"]) for r in pair)
            assert available in (0, 10) and (algorithm != "Ed25519" or available == 10)
            cases[algorithm].append([available or None, 10])
    assert len(rows) == 16
    return cases


def certificate_cases():
    """Keep all 16 issuer/subject pairs in sync with the four X.509 readers."""
    names = ("ecdsa", "mldsa44", "mldsa65", "mldsa87")
    readers = ("ct-go", "go1.26.6", "go1.27.5", "openssl3.5.10")
    with (ROOT / "projects/issuer-matrix/results.csv").open(encoding="ascii") as f:
        rows = list(csv.DictReader(f))
    counts = {}
    for row in rows:
        key = (row["issuer"], row["subject"], row["reader"])
        assert key not in counts
        n, path, public, both = (int(row[k]) for k in ("trials", "path_ok", "key_ok", "both_ok"))
        # This view labels a cell by which checks passed every trial.
        assert n == 5 and path in (0, n) and public in (0, n) and both == min(path, public)
        counts[key] = [path, public, both, n]
    assert len(counts) == len(names) ** 2 * len(readers)
    return {f"{ca}/{leaf}": {reader: counts[ca, leaf, reader] for reader in readers}
            for ca in names for leaf in names}


def security_previews(page):
    """Embed measured counts and sizes in the offline page, in display order."""
    root = ROOT / "projects/security-interop"
    providers = [
        ("JDK", "TLSv1.2", "default"), ("JDK", "TLSv1.3", "default"),
        ("OPENSSL", "TLSv1.2", "default"), ("OPENSSL", "TLSv1.3", "default"),
        ("OPENSSL", "TLSv1.3", "X25519MLKEM768"),
    ]
    auth = [("NONE", "false"), ("OPTIONAL", "false"), ("OPTIONAL", "true"), ("REQUIRE", "true")]
    counts = []
    for revision in ("before", "after"):
        with (root / f"{revision}.csv").open(encoding="ascii") as stream:
            rows = list(csv.DictReader(stream))
        fields = ("provider", "tls", "groups", "auth", "client_cert")
        indexed = {tuple(r[f] for f in fields): r for r in rows}
        assert len(rows) == len(indexed) == len(providers) * len(auth)
        for row in rows:
            assert row["connected"] == "true"
            assert (row["metadata"], row["events"]) in {("false", "0"), ("true", "1")}
        counts.append([[int(indexed[p + a]["events"]) for a in auth] for p in providers])

    with (root / "interop.csv").open(encoding="ascii") as stream:
        trials = list(csv.DictReader(stream))
    sizes = []
    for name in ("ML-DSA-44", "ML-DSA-65", "ML-DSA-87", "ML-KEM-768", "ML-KEM-1024"):
        records = [r for r in trials if r["algorithm"] == name]
        dimensions = {(r["message_bytes"], r["context_bytes"]) for r in records}
        expected = {(str(n), str(c)) for n in (0, 1, 1024, 16384) for c in (0, 16)}
        assert dimensions == (expected if "DSA" in name else {("", "")})
        assert len(records) == len(dimensions)
        (key, body), = {(int(r["public_key_bytes"]), int(r["signature_or_ciphertext_bytes"])) for r in records}
        passed = [sum(int(r[field]) for r in records) for field in ("openssl_to_pqcrypto", "pqcrypto_to_openssl")]
        assert key > 0 and body > 0 and passed == ([200, 200] if "DSA" in name else [100, 100])
        sizes.append([name, key, body, *passed])
    assert len(trials) == 26
    with (ROOT / "projects/jws-tests/results.csv").open(encoding="ascii") as stream:
        signing = list(csv.DictReader(stream))
    families = ["test_promotional_", "test_introductory_", "test_advanced_"]
    conditions = ["unchanged", "other_key", "other_audience"]
    versions = ["original", "proposed"]
    cases = {r["case"] for r in signing}
    assert len(cases) == 7 and len(signing) == 14
    for version in versions:
        assert {r["case"] for r in signing if r["tests"] == version} == cases
    assert [sum(c.startswith(prefix) for c in cases) for prefix in families] == [3, 1, 3]
    assert all(r["unchanged"] == "pass" for r in signing)
    assert all(r["other_key"] in {"pass", "InvalidSignatureError"} for r in signing)
    assert all(r["other_audience"] in {"pass", "InvalidAudienceError", "AssertionError"} for r in signing)
    results = [[[sum(r[condition] != "pass" for r in signing
                     if r["tests"] == version and r["case"].startswith(prefix))
                 for prefix in families] for version in versions] for condition in conditions]
    for name, data in (("tlsCounts", counts), ("pqCases", sizes), ("jwsResults", results),
                       ("nvCases", connector_cases()), ("edgePair", histogram_pair()),
                       ("keyCases", key_cases()), ("zuulCases", zuul_cases()),
                       ("quicCases", quic_cases()), ("jwtCases", jwt_cases()),
                       ("certificateCases", certificate_cases())):
        line = f"    const {name} = " + json.dumps(data, separators=(",", ":")) + ";"
        page, number = re.subn(r"^    const " + name + r" = .+;$", line, page, flags=re.M)
        assert number == 1
    return page


def previews(page):
    """Keep the previews tied to the bundled fixtures."""
    with (ROOT / "projects/docs-navigation/paths.csv").open(encoding="ascii") as stream:
        rows = list(csv.DictReader(stream))
    assert len({r["path"] for r in rows}) == len(rows) == 217
    assert all(re.fullmatch("[PCGEX]{4}", r["path"]) for r in rows)
    assert all(re.fullmatch("0[0-3]{4}", r[k]) for r in rows for k in ("base", "patch"))
    assert all(r["patch"] == r["expected"] for r in rows)
    assert sum(r["base"] != r["patch"] for r in rows) == 6
    rows.sort(key=lambda r: r["base"] == r["patch"])
    paths = [[r["path"], r["base"], r["patch"]] for r in rows]
    value = json.dumps(paths, separators=(",", ":"))
    page, n = re.subn(r"^    const menuPaths = .+;$", f"    const menuPaths = {value};",
                      page, flags=re.M)
    assert n == 1
    viewer = (ROOT / "demos/boundary-latency.html").read_text(encoding="utf-8")
    pairs = json.loads(re.search(r"^const pairs = (.+);$", viewer, re.M)[1])
    assert len(pairs) == 7 and all(len(pair) == 2 for pair in pairs)
    recordings = pairs[0]
    assert [r["concurrency"] for r in recordings] == [4, 24]
    samples = [sorted(r["samples"]["values"]) for r in recordings]
    assert all(len(run) == 1000 and all(type(v) is int and v >= 0 for v in run) for run in samples)
    inventory = ROOT / "projects/pq-readiness-radar/examples/key-reveal/inventory.json"
    scripts = [entry["scriptPubKey"] for entry in json.loads(inventory.read_text(encoding="utf-8"))]
    assert re.fullmatch(r"0014[a-f0-9]{40}", scripts[0])
    assert re.fullmatch(r"76a914[a-f0-9]{40}88ac", scripts[2])
    hashes = [re.findall("..", field) for field in (scripts[0][4:], scripts[2][6:-4])]
    for name, data in (("samples", samples), ("hashes", hashes)):
        value = json.dumps(data, separators=(",", ":"))
        page, count = re.subn(r"^  const " + name + r"=.+;$", "  const " + name + "=" + value + ";",
                              page, flags=re.M)
        assert count == 1
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    sync_ssm(check)
    page = ROOT / "index.html"
    original = page.read_text(encoding="utf-8")
    current = security_previews(previews(LINKS.sub(stamp, original)))
    script, = re.findall(r"<script>(.*?)</script>", current, flags=re.S)
    digest = base64.b64encode(sha256(script.encode()).digest()).decode()
    current, n = re.subn(r"script-src 'sha256-[^']+'", f"script-src 'sha256-{digest}'", current)
    assert n == 1
    chart = ROOT / "assets/measurements.svg"
    expected = draw()
    if check:
        if chart.read_text(encoding="utf-8") != expected:
            raise SystemExit("Rebuild the profile plot with python scripts/update_links.py")
        if current != original:
            raise SystemExit("Run python scripts/update_links.py after rebuilding the demos.")
    else:
        if original != current:
            page.write_text(current, encoding="utf-8")
        chart.write_text(expected, encoding="utf-8")


if __name__ == "__main__":
    main()
