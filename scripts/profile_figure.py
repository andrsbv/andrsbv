"""Build the profile's three small plots from the checked-in measurements."""
import argparse
import csv
import itertools
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects/numerical-checks"
DEST = ROOT / "assets/measurements.svg"


def records(name):
    with (DATA / name).open(encoding="ascii", newline="") as stream:
        return list(csv.DictReader(stream))


def draw():
    counts = records("assignments.csv")
    ratios = records("odds.csv")
    families = ("positive", "negative", "symmetric", "shifted", "off_grid")
    designs = {(r["family"], int(r["exponent"]), int(r["count"])) for r in counts}
    expected = set(itertools.product(families, range(-6, 7), (5, 10, 20, 50, 100)))
    if designs != expected or len(counts) != len(expected):
        raise ValueError("D3 study incomplete")
    totals = {k: sum(int(r[k]) for r in counts) for k in list(counts[0])[3:]}
    if (totals["probes"], totals["cuts"], totals["main_below"]) != (36166, 11622, 2527):
        raise ValueError("D3 results changed")
    if any(v for k, v in totals.items() if k.startswith("pr296") or k in
           ("main_at", "main_above", "main_bounds")):
        raise ValueError("check the regression results")
    failures = sum(int(r["main_below"]) > 0 for r in counts)
    series = [r for r in ratios if r["swapped"] == "0"]
    if len(ratios) != 18 or len(series) != 9 or any(
        float(r["patched"]) != float(r["exact"]) or int(r["product"]) != 4*int(r["n"])**2
        for r in ratios
    ):
        raise ValueError("odds ratio results changed")
    page = (ROOT / "demos/boundary-latency.html").read_text(encoding="utf-8")
    pairs = json.loads(re.search(r"^const pairs = (.+);$", page, re.M)[1])
    traces = [pairs[i][1]["samples"]["values"] for i in (3, 6)]
    def longest(trace):
        return max(len(list(g)) for late, g in itertools.groupby(trace, lambda t: t > 10000) if late)
    if [longest(series) for series in traces] != [14, 7]:
        raise ValueError("deadline streaks changed")
    out = ['''<svg xmlns="http://www.w3.org/2000/svg" role="img" width="960" height="222" viewBox="0 0 960 222">
<title>Three experiments in numerical and systems engineering</title>
<desc>Histogram errors across five domains and thirteen scales. Sample odds ratios for nine tables and their corrected values. Longest runs over ten milliseconds in two HTTP traces.</desc>
<rect width="960" height="222" fill="#112a38"/>
<path d="M320 24V198M640 24V198" stroke="#436273"/>
<g font-family="Arial,Helvetica,sans-serif" fill="#f3f9fc">
<g font-size="21" font-weight="700">
<text x="24" y="39">D3 histogram</text>
<text x="344" y="39">SciPy odds ratio</text>
<text x="664" y="39">Linux HTTP latency</text>
</g>''']
    # Each square shows the number of requested bin counts (0 to 5) with an error.
    for i, family in enumerate(families):
        for j, exp in enumerate(range(-6, 7)):
            n = sum(int(r["main_below"]) > 0 for r in counts
                    if r["family"] == family and int(r["exponent"]) == exp)
            fill = ("#345567", "#a9788a", "#bf7b91", "#db859b", "#f791a7", "#ffb1bf")[n]
            out.append(f'<rect x="{24+21*j}" y="{62+19*i}" width="18" height="15" fill="{fill}"/>')
    out.append('<path d="M344 109H613" stroke="#7493a2" stroke-dasharray="3 4"/>')
    for key, color in (("base", "#ff9fb3"), ("patched", "#a3dcea")):
        points = [(348+32*i,109-10*float(r[key])) for i, r in enumerate(series)]
        path = " ".join(f"{x},{y:.2f}" for x,y in points)
        out.append(f'<polyline points="{path}" stroke="{color}" fill="none" stroke-width="3"/>')
        for x, y in points:
            out.append(f'<circle cx="{x}" cy="{y:.2f}" r="4.7" fill="{color}"/>')
    for i, trace in enumerate(traces):
        y = 71 + 49*i
        for j in range(14):
            fill="#ff9fb3" if j < longest(trace) else "#345567"
            out.append(f'<rect x="{664+j*17}" y="{y}" width="13" height="26" fill="{fill}"/>')
        out.append(f'<text x="935" y="{y+20}" text-anchor="end" font-size="20">{longest(trace)}</text>')
    out.append(f'''<g font-size="17" fill="#c7dce6">
<text x="24" y="193">{failures} / 325 layouts affected</text>
<text x="344" y="193">9 scales · exact ratio 4</text>
<text x="664" y="193">Longest streaks over 10 ms</text>
</g></g></svg>''')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    result = draw()
    if parser.parse_args().check:
        if DEST.read_text(encoding="utf-8") != result:
            raise SystemExit("Regenerate the profile figure")
    else:
        DEST.write_text(result, encoding="utf-8")
