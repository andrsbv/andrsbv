"""Generate public synthetic demos from the actual analyzer; --check guards drift."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pqradar import __version__
from pqradar.bitcoin import load_json, load_outputs
from pqradar.bitcoin_report import html_report as bitcoin_html, LABELS, safe
from pqradar.bitcoin_scenario import analyze_scenario
from pqradar.scenario_report import html_report as scenario_html, CHANGES, MATCHES
from pqradar.report import html_report as source_html
from pqradar.scanner import scan_directory

SCRIPT = r'''const choices=[...document.querySelectorAll('input[name=scenario]')];
const panels=[...document.querySelectorAll('section[data-scenario]')];
function choose(){const current=choices.find(x=>x.checked);for(const panel of panels)panel.hidden=panel.dataset.scenario!==current.value;document.getElementById('status').textContent=current.dataset.summary;}
for(const choice of choices)choice.addEventListener('change',choose);choose();'''


def casebook(reports):
    panels=[]
    names={'none':'Inventory only','exact':'Assume this SEC key is public','equivalent':'Also consider the same point in both SEC encodings'}
    for name, report in reports.items():
        rows=[]
        for record in report['records']:
            matches=', '.join(MATCHES[m['match_kind']] for m in record['scenario_matches'])
            explanation=matches or ('Local script policy remains unresolved' if record['change']=='unresolved' else 'No additional link introduced')
            rows.append(f'''<tr class="{safe(record['change'])}"><th scope="row"><code>{safe(record['record_id'])}</code><small>{safe(record['script_type'])}</small></th><td>{safe(LABELS[record['baseline_assessment']])}</td><td><strong>{safe(CHANGES[record['change']])}</strong><small>{safe(explanation)}</small></td></tr>''')
        n=report['summary']['newly_linkable']
        panels.append(f'''<section data-scenario="{name}" aria-labelledby="title-{name}" {'hidden' if name!='none' else ''}>
<div class="panelhead"><div><p class="eyebrow">SCENARIO / {name.upper()}</p><h2 id="title-{name}">{names[name]}</h2></div><div class="count"><strong>{n}</strong><span>newly linkable records</span></div></div>
<div class="tablewrap"><table><thead><tr><th>Record</th><th>Observed baseline</th><th>Under this assumption</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<div class="links"><a class="button" href="key-reveal-{name}.html">Inspect the full report →</a><a href="key-reveal-{name}.json">JSON evidence</a></div></section>''')
    digest=base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Explore what changes when a Bitcoin public key is revealed. A reproducible, offline what-if lab with exact and equivalent-encoding evidence.">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'"><meta name="referrer" content="no-referrer"><title>Bitcoin Key-Reveal Lab · One key, multiple links</title>
<style>:root{{--ink:#16322e;--muted:#56665e;--line:#d4ded1;--paper:#f5f5ed;--lime:#d9eea0}}*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 system-ui,sans-serif}}main{{max-width:1180px;margin:auto;padding:32px 28px}}nav{{display:flex;justify-content:space-between;gap:20px;align-items:center}}a{{color:#0b5b48;text-underline-offset:4px}}.eyebrow{{font:700 11px/1.6 ui-monospace,monospace;letter-spacing:.12em}}h1{{font-size:clamp(44px,6.3vw,78px);line-height:1.04;letter-spacing:-.055em;margin:54px 0 24px;max-width:850px}}h1 span{{color:#0b6b50}}.intro{{font-size:19px;max-width:790px;color:var(--muted)}}.facts{{display:flex;gap:12px;flex-wrap:wrap;margin:30px 0 44px}}.facts span{{border:1px solid var(--line);padding:6px 12px;border-radius:24px;font-size:13px}}.lab{{display:grid;grid-template-columns:260px 1fr;gap:22px;align-items:start}}aside{{background:var(--ink);color:white;padding:24px;border-radius:12px}}aside h2{{font-size:21px;margin:0 0 12px}}fieldset{{border:0;padding:0;margin:0}}legend{{font-size:13px;color:#c7d6c9;margin-bottom:18px}}.choice{{display:block;border:1px solid #587567;border-radius:7px;padding:14px;margin:12px 0;cursor:pointer}}.choice:has(input:checked){{background:var(--lime);color:var(--ink);border-color:var(--lime)}}.choice strong{{font-size:14px}}.choice small{{display:block;font-size:12px;margin-top:5px}}input{{accent-color:#095b48;margin-right:7px}}aside p{{font-size:13px;color:#d3e0d4}}section[data-scenario]{{border:1px solid var(--line);background:white;border-radius:12px;padding:26px;min-width:0}}.panelhead{{display:flex;gap:24px;align-items:start;justify-content:space-between}}h2{{font-size:24px;line-height:1.2;letter-spacing:-.025em}}.count{{padding:12px 18px;text-align:center;background:#edf2e2;border-radius:9px;min-width:122px}}.count strong{{display:block;font-size:44px;line-height:1.2}}.count span{{font-size:12px;display:block}}table{{width:100%;border-collapse:collapse;font-size:13px;margin-top:20px}}th,td{{text-align:left;vertical-align:top;padding:16px 10px;border-bottom:1px solid var(--line)}}thead th{{font-size:11px;text-transform:uppercase;letter-spacing:.04em}}td small,th small{{display:block;font-weight:400;color:var(--muted);margin-top:5px}}td strong{{font-weight:600}}tr.new_key_link{{background:#eaf5d9}}tr.new_key_link td:last-child{{border-left:3px solid #0b7958}}tr.unresolved td:last-child{{color:#805618}}.links{{display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin-top:24px}}.button{{background:var(--ink);color:white;border-radius:5px;padding:10px 15px;text-decoration:none;font-weight:600;font-size:13px}}.model{{display:grid;grid-template-columns:1fr 1fr;gap:32px;border-block:1px solid var(--line);margin:40px 0 24px;padding:28px 0}}.model p{{color:var(--muted);font-size:14px}}.model h2{{font-size:22px}}footer{{font-size:13px;color:var(--muted)}}a:focus-visible,input:focus-visible{{outline:3px solid #b96b23;outline-offset:5px}}[hidden]{{display:none!important}}@media(max-width:900px){{.lab{{grid-template-columns:1fr}}.choice{{margin:10px 0}}}}@media(max-width:650px){{main{{padding:24px 16px}}.panelhead{{flex-direction:column}}.model{{grid-template-columns:1fr;gap:12px}}.tablewrap{{overflow-x:auto}}table{{min-width:520px}}section[data-scenario]{{padding:18px}}nav{{align-items:start;flex-direction:column}}}}@media print{{aside{{display:none}}.lab{{display:block}}.button{{background:white;color:black}}}}</style></head><body><main>
<nav><span class="eyebrow">PQ READINESS RADAR {__version__} / KEY-REVEAL LAB</span><a href="https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar">Source &amp; quick start ↗</a></nav>
<h1>One public key.<br><span>Multiple hidden links.</span></h1>
<p class="intro">A key hash can look isolated until the matching public key is known. Change one disclosure assumption and inspect which records become linkable—without connecting a wallet.</p>
<div class="facts"><span>7 synthetic output records</span><span>1 assumed public key</span><span>0 → 2 → 3 new links</span><span>Generated by the Python analyzer</span></div>
<div class="lab"><aside><h2>Change the assumption.</h2><fieldset><legend>Choose a disclosure scenario</legend>
<label class="choice"><input type="radio" name="scenario" value="none" checked data-summary="Inventory only: 0 new conditional links."><strong>01 · Inventory only</strong><small>No additional public keys.</small></label>
<label class="choice"><input type="radio" name="scenario" value="exact" data-summary="Exact key bytes: 2 newly linkable records."><strong>02 · Reveal one key</strong><small>Match its exact serialized bytes.</small></label>
<label class="choice"><input type="radio" name="scenario" value="equivalent" data-summary="Same point, both encodings: 3 newly linkable records."><strong>03 · Follow both encodings</strong><small>Also derive the other SEC encoding of that same curve point.</small></label>
</fieldset><p id="status" role="status" aria-live="polite"></p><p>These are precomputed synthetic scenarios. Selecting one displays its generated report; it does not query a blockchain or analyze uploaded data.</p></aside><div>{''.join(panels)}</div></div>
<div class="model"><div><h2>The baseline stays honest.</h2><p>Two records already had visible keys and one record was already linked in the supplied inventory. They are not counted as new. The locally known witness script stays unresolved. Only the three key-hash records change under the appropriate assumption.</p></div><div><h2>Reproduce every transition.</h2><p>Run <code>pq-radar bitcoin-scenario</code> on local public-output data and a public-key list. Exact and derived matches remain labeled. Reports omit key bytes, transaction IDs, addresses and amounts.</p><a href="https://github.com/andrsbv/andrsbv/blob/main/projects/pq-readiness-radar/docs/key-reveal.md">Read the model &amp; reproduce this lab →</a></div></div>
<p>A conditional link is not proof that a key was publicly disclosed, that a record is spendable, or that a quantum attack is practical. Counts are records, not funds at risk. No wallet-safety score or migration recommendation is produced.</p>
<footer>Built by Andrés Bohórquez · MIT · No telemetry or external assets · <a href="bitcoin-demo.html">Original exposure inventory</a> · <a href="https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar/examples/key-reveal">Synthetic fixtures</a></footer>
</main><script>{SCRIPT}</script></body></html>'''


def source_demo(fixture):
    # A demo is a declared fixture, not the working directory around it.
    # CI compileall and local editors can add caches or other untracked files.
    # Copy only the three declared sources; never execute/import them.
    with tempfile.TemporaryDirectory(prefix='pq-source-demo-') as directory:
        target=Path(directory)
        for name in ('pq_candidate.py', 'service.py', 'session.ts'):
            (target/name).write_bytes((fixture/name).read_bytes())
        return scan_directory(target)


def artifacts():
    fixture=ROOT/'examples/key-reveal'
    inventory=load_json(fixture/'inventory.json')
    keys=load_json(fixture/'public-keys.json')
    reports={
        'none':analyze_scenario(inventory,[]),
        'exact':analyze_scenario(inventory,keys),
        'equivalent':analyze_scenario(inventory,keys,include_equivalent_encodings=True),
    }
    assert [r['summary']['newly_linkable'] for r in reports.values()]==[0,2,3]
    assert all(r['summary']['total']==7 and r['summary']['unresolved']==1 and not r['coverage']['incomplete'] for r in reports.values())
    result={'key-reveal-lab.html':casebook(reports)}
    for name,report in reports.items():
        result[f'key-reveal-{name}.json']=json.dumps(report,indent=2,ensure_ascii=True)+'\n'
        result[f'key-reveal-{name}.html']=scenario_html(report)
    for name,report,renderer in [
        ('bitcoin-demo',load_outputs(ROOT/'examples/bitcoin/demo-utxos.json'),bitcoin_html),
        ('demo-report',source_demo(ROOT/'examples/demo-project'),source_html),
    ]:
        result[name+'.json']=json.dumps(report,indent=2,ensure_ascii=True)+'\n'
        result[name+'.html']=renderer(report)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    files=artifacts()
    if args.check:
        stale=[name for name,content in files.items() if not (ROOT/'docs'/name).exists() or (ROOT/'docs'/name).read_text()!=content]
        if stale:
            parser.exit(1,'Demo artifacts differ: '+', '.join(stale)+'\n')
        print(f'{len(files)} generated artifacts match the current analyzer and fixtures.')
    else:
        for name,content in files.items():
            (ROOT/'docs'/name).write_text(content)
        print(f'Wrote {len(files)} synthetic demo artifacts.')


if __name__=='__main__':
    main()
