"""Generate the offline Session Manager comparison from the six measured CSVs."""
import base64
import csv
import json
import re
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects/ssm-hybrid-tls"
DEMO = ROOT / "demos/ssm-tls.html"
PROFILES = {
    "x-first": "hybrid+P384",
    "p-first": "hybrid+P384-first",
    "hybrid": "hybrid-capable",
    "x25519": "X25519-only",
    "p384": "P384-only",
}


def zuul_cases():
    """Validate the full matrix before pooling results across clients and Go versions."""
    axes = ("build", "factory", "auth", "handler")
    grouped = {}
    for version in ("go1.26.6", "go1.27.5"):
        with (DATA / "zuul" / f"{version}.csv").open(encoding="ascii") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 64
        for r in rows:
            assert r["go"] == version and r["trials"] == "5"
            case = tuple(r[k] for k in axes)
            pair = (version, r["binary"])
            samples = grouped.setdefault(case, {})
            assert pair not in samples
            samples[pair] = r

    results = {}
    for build in ("base", "patched"):
        for factory in ("zuul", "netty"):
            for auth in ("NONE", "OPTIONAL"):
                cells = []
                groups = set()
                for handler in ("original", "group", "optional", "both"):
                    rows = grouped[build, factory, auth, handler]
                    assert len(rows) == 4
                    assert {key[1] for key in rows} == {"sessionmanagerplugin", "ssmcli"}
                    groups.update(r["negotiated"] for r in rows.values())
                    total = sum(int(r["trials"]) for r in rows.values())
                    events = sum(int(r["events"]) * int(r["trials"]) for r in rows.values())
                    assert total == 20
                    tags = {r["tag"] for r in rows.values()}
                    assert len(tags) == 1
                    for r in rows.values():
                        if r["events"] == "0":
                            assert r["metadata"] == r["tag"] == ""
                        else:
                            assert r["events"] == "1" and r["tag"] == (r["metadata"] or "unknown")
                            assert r["metadata"] in ("", r["negotiated"])
                    cells.append([events, total, tags.pop()])
                assert len(groups) == 1 and groups <= {"X25519", "X25519MLKEM768"}
                results[f"{build}/{factory}/{auth}"] = [groups.pop(), cells]
    return results


def cases():
    result = {}
    for version in ("1.26.6", "1.27.5"):
        for library in ("boringssl", "openssl", "go"):
            prefix = "" if library == "go" else f"native/{library}-"
            with (DATA / f"{prefix}go{version}.csv").open(encoding="ascii") as stream:
                rows = list(csv.DictReader(stream))
            by_key = {(r["binary"], r["server"], r["build"]): r for r in rows}
            assert len(rows) == len(by_key) == 20
            for client, binary in (("plugin", "sessionmanagerplugin"), ("ssmcli", "ssmcli")):
                for option, server in PROFILES.items():
                    pair = [by_key[binary, server, b] for b in ("base", "patched")]
                    sizes = [int(r["first_flight_bytes"]) for r in pair]
                    assert sizes[1] - sizes[0] == 1222 and 0 < sizes[0] < sizes[1] <= 1600
                    case = result.setdefault(f"{version}/{client}/{option}", {"sizes": sizes})
                    assert case["sizes"] == sizes
                    cells = []
                    for i, r in enumerate(pair):
                        assert r["go"] == "go" + version and r["tlsmlkem"] == str(i)
                        assert r["trials"] == "5" and r["retry"] in ("true", "false")
                        assert r["offered_hybrid"] == (["false", "true"][i] if library == "go" else "")
                        group = r["selected"]
                        assert group in ("X25519", "CurveP384", "X25519MLKEM768")
                        assert (group == "X25519MLKEM768") == (i == 1 and server.startswith("hybrid"))
                        if group == "X25519MLKEM768":
                            assert r["retry"] == "false"
                        cells.append([group.replace("CurveP384", "P-384"), 2 if r["retry"] == "true" else 1])
                    case[library] = cells
    # The interactive notes depend on which peers agree and when a retry occurs.
    for key, case in result.items():
        version, _, option = key.split("/")
        assert case["openssl"] == case["go"], key
        if option in ("x-first", "p-first"):
            preferred = "X25519" if option == "x-first" else "P-384"
            initial = "X25519" if version == "1.26.6" else "P-384"
            assert case["go"][0] == [initial, 1], key
            assert case["boringssl"][0] == [preferred, 1 if initial == preferred else 2], key
        else:
            assert case["boringssl"] == case["go"], key
            if option != "hybrid":
                assert case["go"][0] == case["go"][1], key
    return result


def render():
    source = DEMO.read_text(encoding="utf-8")
    line = "const cases = " + json.dumps(cases(), separators=(",", ":")) + ";"
    page, count = re.subn(r"^const cases = .*;$", line, source, flags=re.M)
    assert count == 1
    script, = re.findall(r"<script>(.*?)</script>", page, flags=re.S)
    digest = base64.b64encode(sha256(script.encode()).digest()).decode()
    page, count = re.subn(r"script-src 'sha256-[^']+'", f"script-src 'sha256-{digest}'", page)
    assert count == 1
    return page


def sync(check):
    page = render()
    version = sha256(page.encode()).hexdigest()[:10]
    files = {DEMO: page}
    for path in (DATA / "README.md", ROOT / "README.md"):
        text = path.read_text(encoding="utf-8")
        updated, n = re.subn(r"demos/ssm-tls\.html\?v=[a-f0-9]+", "demos/ssm-tls.html?v=" + version, text)
        assert n == 1
        files[path] = updated
    for path, expected in files.items():
        if path.read_text(encoding="utf-8") != expected:
            if check:
                raise SystemExit(f"Run python scripts/update_links.py to refresh {path.name}")
            path.write_text(expected, encoding="utf-8")
