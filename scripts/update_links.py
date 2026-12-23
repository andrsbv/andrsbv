
"""Refresh portfolio URLs after rebuilding the local demos or preview figures."""

import argparse
import base64
import csv
import json
from hashlib import sha256
from pathlib import Path
import re

from profile_figure import draw

ROOT = Path(__file__).resolve().parents[1]
LINKS = re.compile(r'(src|href)="((?:assets|demos|projects)/[^"?]+\.(?:svg|html))(?:\?v=[a-f0-9]+)?"')


def stamp(match):
    attribute, filename = match.groups()
    version = sha256((ROOT / filename).read_bytes()).hexdigest()[:10]
    return f'{attribute}="{filename}?v={version}"'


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
    page = ROOT / "index.html"
    original = page.read_text(encoding="utf-8")
    current = previews(LINKS.sub(stamp, original))
    script, = re.findall(r"<script>(.*?)</script>", current, flags=re.S)
    digest = base64.b64encode(sha256(script.encode()).digest()).decode()
    current, n = re.subn(r"script-src 'sha256-[^']+'", f"script-src 'sha256-{digest}'", current)
    assert n == 1
    chart = ROOT / "assets/measurements.svg"
    expected = draw()
    if parser.parse_args().check:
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
