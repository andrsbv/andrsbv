"""Render the GitHub README figure from the public detector replay CSVs.

Use the experiments/detectors directory of andrsbv/six-state-boundary
revision f864e1b765562fd3f8e7d4cb33e6a77200c33489. No network or packages.
"""
import argparse
import csv
from pathlib import Path

DEST = Path(__file__).resolve().parents[1] / "assets/detector-order.svg"


def figure(directory):
    with (directory / "illinois-adjusted.csv").open(encoding="ascii") as f:
        zz = next(r for r in csv.reader(f) if r[0] == "ZZ")
    counts = [int(x) for x in zz[1:]]
    rows = []
    for revision in ["base", "pr71"]:
        with (directory / f"{revision}.csv").open(encoding="ascii") as f:
            rows.append(list(csv.DictReader(f)))
    cases = [[(r["source"], r["order"]) for r in data] for data in rows]
    if cases[0] != cases[1] or len(set(cases[0])) != 112 or len(cases[0]) != 112:
        raise ValueError("need the same 112 orders in both files")
    failed = [[float(r["max_abs"]) > 1e-4 for r in data] for data in rows]
    if [sum(v) for v in failed] != [104, 0]:
        raise ValueError("the surrounding README needs a fresh interpretation")
    out = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 268" width="960" height="268" role="img">
<title>How record order affects two-qubit tomography</title>
<desc>Four Illinois ZZ counts routed to their detector pairs. Of 112 orders, the base exceeded a matrix entry tolerance of 0.0001 in 104 cases. PR 71 exceeded it in zero.</desc>
<rect width="960" height="268" fill="#112a38"/>
<path d="M465 26V242" stroke="#4a6b7a"/>
<g font-family="Arial,Helvetica,sans-serif" fill="#f5fbff">
<g font-size="19" font-weight="700"><text x="28" y="40">JSON order</text><text x="435" y="40" text-anchor="end">Detector pair</text><text x="495" y="40">Fits outside tolerance</text></g>
<g fill="none" stroke="#2a4755" stroke-dasharray="3 5"><path d="M156 61V209M188 61V209M220 61V209M252 61V209M284 61V209"/></g>
<g font-size="17" font-family="Consolas,monospace">''']
    order = [0, 2, 3, 1]
    for i, k in enumerate(order):
        y, z = 76 + 39*i, 76 + 39*k
        color = "#ff99a9" if i != k else "#b7cfdb"
        basis = ("HH", "HV", "VH", "VV")[k]
        ids = ("0,1", "0,3", "2,1", "2,3")[k]
        path = f"M140 {y} C204 {y} 224 {z} 292 {z}"
        out.extend([
            f'<text x="28" y="{y+6}" fill="{color}">{basis}</text>',
            f'<text x="124" y="{y+6}" text-anchor="end">{counts[k]:,}</text>',
            f'<path d="{path}" stroke="#112a38" stroke-width="9" fill="none"/>',
            f'<path d="{path}" stroke="{color}" stroke-width="2.7" fill="none"/>',
            f'<circle cx="140" cy="{y}" r="3" fill="{color}"/>',
            f'<circle cx="292" cy="{z}" r="3" fill="{color}"/>',
            f'<text x="305" y="{z+6}" fill="{color}">({ids})</text>',
            f'<text x="438" y="{z+6}" text-anchor="end">{counts[k]:,}</text>',
        ])
    out.append('</g>')
    for i, flags in enumerate(failed):
        y = 61 + i*84
        label = ("Base", "PR 71")[i]
        out.extend([
            f'<text x="495" y="{y+17}" font-size="17">{label}</text>',
            f'<text x="495" y="{y+46}" font-weight="700" font-size="22">{sum(flags)} / 112</text>',
        ])
        for j, miss in enumerate(flags):
            x, cy = 600 + (j%28)*12, y+6+(j//28)*12
            if miss:
                out.append(f'<rect x="{x-4}" y="{cy-4}" width="8" height="8" fill="#ff99a9"/>')
            else:
                out.append(f'<circle cx="{x}" cy="{cy}" r="3.5" fill="none" stroke="#a4c5d5" stroke-width="1.4"/>')
    out.append('''<g font-size="16" fill="#cadae1">
<text x="28" y="240">Illinois · ZZ setting · four outcomes</text>
<text x="495" y="240">One mark per file · tolerance 0.0001</text>
</g></g></svg>''')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    svg = figure(args.directory)
    if args.check:
        if DEST.read_text(encoding="utf-8") != svg:
            raise SystemExit("Regenerate the detector figure")
    else:
        DEST.write_text(svg, encoding="utf-8")
