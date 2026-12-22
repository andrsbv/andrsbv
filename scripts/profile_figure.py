"""Render the GitHub README figure from the public detector replay CSVs.

Use the experiments/detectors directory of andrsbv/six-state-boundary
revision 52b68e342898332d33f4065b68841068c70e5a26. No network or packages.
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


def collision_figure(directory):
    """Use the same Illinois counts and per-setting totals as the browser."""
    with (directory / "illinois-adjusted.csv").open(encoding="ascii") as f:
        zz = next(row for row in csv.DictReader(f) if row["setting"] == "ZZ")
    hh, hv = int(zz["n00"]), int(zz["n01"])
    with (directory / "merged-collisions.csv").open(encoding="ascii") as f:
        parent = list(csv.DictReader(f))
    with (directory / "guard-collisions.csv").open(encoding="ascii") as f:
        patch = list(csv.DictReader(f))
    keys = {(s, a + b) for s in ("illinois", "waterloo") for a in "ZXY" for b in "ZXY"}
    for rows in (parent, patch):
        if len(rows) != len(keys) or {(r["source"], r["setting"]) for r in rows} != keys:
            raise ValueError("need all settings from both sources")
    changed = sum(int(r["changed"]) for r in parent)
    kept = sum(int(r["unchanged"]) for r in parent)
    total = kept + changed
    if (hh, hv, changed, kept) != (40230, 150, 3888, 1296) or any(
        (r["preserved"], r["rejected"]) != ("24", "288") for r in patch
    ):
        raise ValueError("review the profile text against the new measurements")
    width = 412 * changed / total
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 248" width="960" height="248" role="img">
<title>Two rows with one detector ID</title>
<desc>Exchanging HH and HV changes which of the two counts appears first in the Illinois ZZ setting. Across two tables, {kept:,} of {total:,} malformed trials still produced the original counts.</desc>
<rect width="960" height="248" fill="#112a38"/>
<path d="M465 26V222" stroke="#527384"/>
<g font-family="Arial,Helvetica,sans-serif" fill="#f5fbff">
<g font-size="22" font-weight="700">
<text x="28" y="44">Illinois · detector pair (0,1)</text>
<text x="500" y="44">{total:,} trials with a duplicated ID</text>
</g>
<g font-size="18" fill="#bdd2de">
<text x="28" y="86">File order</text>
<text x="218" y="86">First count</text>
<text x="433" y="86" text-anchor="end">Second</text>
</g>
<path d="M28 99H433M28 159H433" stroke="#385563"/>
<g font-size="22">
<text x="28" y="138">HH</text><text x="105" y="138">HV</text>
<text x="28" y="199">HV</text><text x="105" y="199">HH</text>
</g>
<path d="M68 130H94m-7 -7 7 7 -7 7 M68 191H94m-7 -7 7 7 -7 7" fill="none" stroke="#b7d1dd" stroke-width="2.5"/>
<g font-size="29" font-weight="700" text-anchor="end">
<text x="304" y="139" fill="#ffa4b7">{hh:,}</text><text x="433" y="139">{hv:,}</text>
<text x="304" y="200">{hv:,}</text><text x="433" y="200" fill="#ffa4b7">{hh:,}</text>
</g>
<rect x="500" y="76" width="{width:g}" height="28" fill="#ffa4b7"/>
<rect x="{504 + width:g}" y="76" width="{412 - width:g}" height="28" fill="#a4c9db"/>
<g font-size="21">
<rect x="500" y="135" width="14" height="14" fill="#ffa4b7"/>
<text x="528" y="150">Counts changed</text>
<rect x="500" y="182" width="14" height="14" fill="#a4c9db"/>
<text x="528" y="197">Counts matched</text>
</g>
<g font-size="25" font-weight="700" text-anchor="end">
<text x="916" y="151">{changed:,} · {changed / total:.0%}</text>
<text x="916" y="198">{kept:,} · {kept / total:.0%}</text>
</g></g></svg>
'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for destination, svg in (
        (DEST, figure(args.directory)),
        (DEST.with_name("detector-collision.svg"), collision_figure(args.directory)),
    ):
        if args.check:
            if destination.read_text(encoding="utf-8") != svg:
                raise SystemExit(f"Regenerate {destination.name}")
        else:
            destination.write_text(svg, encoding="utf-8")
