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
<div class="panelhead"><div><p class="eyebrow">02 / RESULT · {name.upper()}</p><h2 id="title-{name}">{names[name]}</h2></div><div class="count"><strong>{n}</strong><span>newly linkable records</span></div></div>
<div class="tablewrap"><table><thead><tr><th>Record</th><th>Observed baseline</th><th>Under this assumption</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<div class="links"><a class="button" href="key-reveal-{name}.html">Inspect the full report →</a><a href="key-reveal-{name}.json">JSON evidence</a></div></section>''')
    digest=base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Explore what changes when a Bitcoin public key is revealed. A reproducible, offline what-if lab with exact and equivalent-encoding evidence.">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'"><meta name="referrer" content="no-referrer"><title>Bitcoin Key-Reveal Lab · Disclosure workbench</title>
<style>
:root{{--ink:#17212b;--muted:#526170;--line:#d4dbe2;--paper:#fff;--blue:#174a91;--change:#fff1c9;--rail:#f2f5f8}}
*{{box-sizing:border-box}}body{{margin:0;background:#e9edf1;color:var(--ink);font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}main{{max-width:1240px;margin:32px auto;background:var(--paper);border:1px solid #b8c3ce;padding:0 32px 24px}}nav{{min-height:62px;display:flex;justify-content:space-between;gap:20px;align-items:center;border-bottom:1px solid var(--line)}}a{{color:var(--blue);text-underline-offset:3px}}.eyebrow{{font:11px/1.5 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.05em}}nav .eyebrow{{font-weight:700}}nav a{{font:12px ui-monospace,monospace}}h1{{font-size:32px;line-height:1.15;letter-spacing:-.03em;margin:34px 0 14px;font-weight:650}}.intro{{font-size:16px;max-width:820px;color:var(--muted);margin:0}}.facts{{display:flex;flex-wrap:wrap;margin:28px -32px 0;border-block:1px solid var(--line);background:var(--rail)}}.facts span{{padding:10px 18px;border-right:1px solid var(--line);font:11px/1.5 ui-monospace,monospace}}.facts span:last-child{{border:0}}.lab{{display:grid;grid-template-columns:230px minmax(0,1fr);margin:0 -32px;border-bottom:1px solid #b8c3ce;align-items:stretch}}aside{{background:var(--rail);border-right:1px solid var(--line);padding:24px 18px}}aside h2{{font:700 12px/1.5 ui-monospace,monospace;letter-spacing:.03em;margin:0 0 20px}}fieldset{{border:0;padding:0;margin:0}}legend{{font:11px/1.6 ui-monospace,monospace;color:var(--muted);margin-bottom:9px}}.choice{{display:block;border:1px solid transparent;border-bottom-color:var(--line);padding:12px 9px;margin:3px 0;cursor:pointer}}.choice:has(input:checked){{border:1px solid var(--blue);background:white;box-shadow:inset 3px 0 var(--blue)}}.choice strong{{font-size:12px;font-weight:650}}.choice small{{display:block;font-size:11px;line-height:1.5;margin:5px 0 0 21px;color:var(--muted)}}input{{accent-color:var(--blue);margin:0 7px 0 0}}aside p{{font-size:11px;color:var(--muted)}}#status{{padding-top:15px;border-top:1px solid var(--line);font:12px/1.6 ui-monospace,monospace;color:var(--ink)}}section[data-scenario]{{padding:24px;min-width:0}}.panelhead{{display:flex;gap:18px;align-items:start;justify-content:space-between;min-height:120px}}.panelhead .eyebrow{{color:var(--muted);margin:0 0 10px}}h2{{font-size:20px;line-height:1.3;font-weight:600;letter-spacing:-.02em;margin:0}}.count{{border-left:1px solid var(--line);padding-left:24px;text-align:right;min-width:145px}}.count strong{{display:block;font:500 52px/1 ui-monospace,monospace;letter-spacing:-.08em}}.count span{{font:10px/1.5 ui-monospace,monospace;display:block;margin-top:8px;color:var(--muted)}}table{{width:100%;border-collapse:collapse;font-size:12px}}th,td{{text-align:left;vertical-align:top;padding:14px 12px;border-bottom:1px solid var(--line)}}thead th{{font:10px/1.5 ui-monospace,monospace;text-transform:uppercase;letter-spacing:.04em;background:#f5f7f9;border-top:1px solid var(--line)}}th code{{font:11px ui-monospace,monospace;font-weight:500}}td small,th small{{display:block;font-weight:400;color:var(--muted);margin-top:4px;font-size:11px}}td strong{{font-weight:600}}tr.new_key_link{{background:var(--change)}}tr.new_key_link td:last-child{{box-shadow:inset 3px 0 #b67800}}tr.unresolved td:last-child{{background:repeating-linear-gradient(135deg,#fff,#fff 6px,#f6f6f6 6px,#f6f6f6 7px)}}.links{{display:flex;gap:18px;align-items:center;flex-wrap:wrap;margin-top:22px;font-size:12px}}.button{{background:var(--blue);color:white;padding:8px 12px;text-decoration:none;font:12px/1.5 ui-monospace,monospace}}.button:hover{{background:#12365f}}.model{{display:grid;grid-template-columns:1fr 1fr;gap:36px;border-bottom:1px solid var(--line);padding:26px 0;margin-bottom:20px}}.model h2{{font-size:15px}}.model p{{color:var(--muted);font-size:12px}}.model a{{font-size:12px}}main>p:last-of-type{{max-width:950px;font-size:12px;color:var(--muted)}}footer{{font:10px/1.7 ui-monospace,monospace;color:var(--muted);margin-top:24px}}a:focus-visible,input:focus-visible{{outline:3px solid #b96b23;outline-offset:4px}}[hidden]{{display:none!important}}
@media(max-width:900px){{main{{margin:0;border:0}}.lab{{grid-template-columns:1fr}}aside{{border-right:0;border-bottom:1px solid var(--line)}}fieldset{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}}legend{{margin-bottom:10px}}.choice{{margin:0;border-color:var(--line)}}aside h2{{margin-bottom:12px}}aside p{{max-width:720px}}#status{{margin-bottom:0}}}}@media(max-width:650px){{main{{padding:0 16px 20px}}nav{{align-items:start;flex-direction:column;justify-content:center;gap:6px;padding:12px 0}}h1{{font-size:28px}}.facts,.lab{{margin-left:-16px;margin-right:-16px}}.facts span{{flex:1 1 45%;border-bottom:1px solid var(--line)}}fieldset{{display:block}}.choice{{margin:8px 0}}.panelhead{{gap:16px;min-height:0;margin-bottom:24px}}.panelhead h2{{font-size:17px}}.count{{min-width:110px;padding-left:14px}}.count strong{{font-size:42px}}.model{{grid-template-columns:1fr;gap:18px}}.tablewrap{{overflow-x:auto}}table{{min-width:510px}}section[data-scenario]{{padding:20px 16px}}}}
@media print{{body{{background:white}}main{{margin:0;border:0}}aside{{display:none}}.lab{{display:block;margin:0}}.button{{background:white;color:black}}.model{{break-inside:avoid}}}}
</style></head><body><main>
<nav><span class="eyebrow">PQ READINESS RADAR {__version__} / KEY-REVEAL LAB</span><a href="https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar">Source &amp; quick start ↗</a></nav>
<h1>Bitcoin disclosure workbench</h1>
<p class="intro">Select a public-key disclosure assumption. Inspect the changed records, compare their evidence with the original inventory, and open the generated report.</p>
<div class="facts"><span>INPUT / inventory.json · 7 records</span><span>ASSUMPTION / public-keys.json · 1 key</span><span>MODE / offline fixture</span><span>ENGINE / pq-radar {__version__}</span></div>
<div class="lab"><aside><h2>01 / SCENARIO INPUT</h2><fieldset><legend>Choose a disclosure scenario</legend>
<label class="choice"><input type="radio" name="scenario" value="none" checked data-summary="Inventory only: 0 new conditional links."><strong>01 · Inventory only</strong><small>No additional public keys.</small></label>
<label class="choice"><input type="radio" name="scenario" value="exact" data-summary="Exact key bytes: 2 newly linkable records."><strong>02 · Reveal one key</strong><small>Match its exact serialized bytes.</small></label>
<label class="choice"><input type="radio" name="scenario" value="equivalent" data-summary="Same point, both encodings: 3 newly linkable records."><strong>03 · Follow both encodings</strong><small>Also derive the other SEC encoding of that same curve point.</small></label>
</fieldset><p id="status" role="status" aria-live="polite"></p><p>These are precomputed synthetic scenarios. Selecting one displays its generated report; it does not query a blockchain or analyze uploaded data.</p></aside><div>{''.join(panels)}</div></div>
<div class="model"><div><h2>03 / Unchanged evidence</h2><p>Two records already had visible keys and one record was already linked in the supplied inventory. They are not counted as new. The locally known witness script stays unresolved. Only the three key-hash records change under the appropriate assumption.</p></div><div><h2>04 / Reproduction</h2><p>Run <code>pq-radar bitcoin-scenario</code> on local public-output data and a public-key list. Exact and derived matches remain labeled. Reports omit key bytes, transaction IDs, addresses and amounts.</p><a href="https://github.com/andrsbv/andrsbv/blob/main/projects/pq-readiness-radar/docs/key-reveal.md">Read the model &amp; reproduce this lab →</a></div></div>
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
