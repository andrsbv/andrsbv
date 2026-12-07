"""Private-by-default, self-contained Bitcoin evidence views."""
import base64
import hashlib
import html
import json

from .bitcoin import STATES

LABELS = {"key_visible": "Key visible in output", "key_linked": "Key linked across outputs",
          "commitment_only": "Key hash only in this inventory", "script_policy_unknown": "Script policy needs review",
          "unspendable_template": "OP_RETURN template", "unsupported": "Unsupported template", "invalid": "Invalid input"}


def safe(value):
    return html.escape(json.dumps(str(value), ensure_ascii=True)[1:-1], quote=True)


def text_report(report):
    lines = [f"Bitcoin Exposure Lens / PQ Readiness Radar {report['tool_version']}", report["scope"]]
    lines.extend(f"{LABELS[state]}: {report['summary'][state]}" for state in STATES)
    for row in report["records"]:
        sources = ", ".join(row["linked_records"])
        lines.append(f"{row['record_id']} (input index {row['input_index']}) {row['script_type']} [{row['assessment']}]" + (f" <- {sources}" if sources else ""))
        if row.get("input_error"):
            lines.append("  Input check: " + row["input_error"])
    if report["coverage"]["incomplete"]:
        lines.append("INCOMPLETE: invalid or unsupported records need review.")
    lines.extend(["No category means quantum-safe, compromised or recommended to move funds.", report["privacy"]])
    return "\n".join(lines) + "\n"


SCRIPT = r'''const search=document.getElementById('search');
const category=document.getElementById('category');
const rows=[...document.querySelectorAll('article[data-state]')];
function filter(){let shown=0;const q=search.value.toLowerCase();
for(const row of rows){row.hidden=!( (!category.value||row.dataset.state===category.value)&&row.textContent.toLowerCase().includes(q));if(!row.hidden)shown++;}
document.getElementById('shown').textContent=shown+' / '+rows.length+' records';
document.getElementById('empty').hidden=shown!==0;}
search.addEventListener('input',filter);category.addEventListener('change',filter);
document.getElementById('reset').addEventListener('click',()=>{search.value='';category.value='';filter();});
for(const link of document.querySelectorAll('a[data-record]'))link.addEventListener('click',()=>{search.value='';category.value='';filter();});
filter();'''


def html_report(report):
    digest = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    cards = []
    for row in report["records"]:
        links = " · ".join(f'<a data-record href="#{safe(source)}">{safe(source)}</a>' for source in row["linked_records"])
        if links:
            links = f'<div class="trace"><span>HASH160 match from</span> {links}<small>{row["matching_output_count"]} matching source record(s); at most 8 shown.</small></div>'
        checks = "".join(f'<li><code>{safe(c["field"])}</code>: commitment verified · {safe(c["template"])}</li>' for c in row["local_commitments"])
        checks = f'<ul>{checks}</ul><p class="muted">These preimages were supplied locally. Their presence does not prove prior on-chain disclosure.</p>' if checks else '<p class="muted">No local preimage was verified for this record.</p>'
        reuse = {True: "Reported by the export; review prior spends locally.", False: "Not flagged by the export; this does not prove no prior key disclosure.", None: "Not reported. Historical reuse remains unknown."}[row["reused_reported"]]
        error = f'<p class="input-error">Input check: <code>{safe(row["input_error"])}</code></p>' if row.get("input_error") else ""
        state = row["assessment"]
        cards.append(f'''<article id="{safe(row['record_id'])}" data-state="{safe(state)}">
<div class="recordhead"><h3>{safe(row['record_id'])}</h3><span class="badge">{safe(LABELS[state])}</span></div>
<p class="mono">{safe(row['script_type'])} · input array index {row['input_index']}</p>
<p>{safe(row['evidence'])}</p>{links}{error}
<details><summary>Evidence boundaries &amp; next review</summary>
<h4>Local script commitments</h4>{checks}<h4>Bitcoin Core reuse metadata</h4><p>{safe(reuse)}</p>
<h4>Next review</h4><p>{safe(row['follow_up'])}</p></details></article>''')
    summary = report["summary"]
    metrics = "".join(f'<div><strong>{summary[state]}</strong><span>{safe(LABELS[state])}</span></div>' for state in ("key_visible", "key_linked", "commitment_only", "script_policy_unknown"))
    options = "".join(f'<option value="{state}">{label}</option>' for state, label in LABELS.items())
    limitations = "".join(f"<li>{safe(line)}</li>" for line in report["limitations"])
    references = " · ".join(f'<a href="{safe(url)}">{safe(name)}</a>' for name, url in report["references"].items())
    coverage = "Needs review: unsupported or invalid records are present." if report["coverage"]["incomplete"] else "All supplied records were processed within the supported input bounds."
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer"><title>Bitcoin Exposure Lens — Evidence report</title>
<style>
:root{{--ink:#192d2b;--muted:#536460;--paper:#f6f6ef;--line:#d7dfd6;--accent:#934c13}}*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:16px/1.65 system-ui,sans-serif}}main{{max-width:1120px;margin:auto;padding:40px 28px}}a{{color:#0b5b48;text-underline-offset:4px}}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{{outline:3px solid var(--accent);outline-offset:3px}}header{{padding:20px 0 28px;border-bottom:1px solid var(--line)}}.eyebrow{{font:700 12px ui-monospace,monospace;letter-spacing:.12em;text-transform:uppercase;color:var(--accent)}}h1{{font-size:clamp(32px,5vw,58px);line-height:1.1;letter-spacing:-.045em;margin:22px 0}}h2{{font-size:25px;letter-spacing:-.025em}}h3{{font-size:20px;margin:0}}h4{{margin-bottom:6px}}.lede{{max-width:780px;font-size:18px;color:var(--muted)}}.scope{{padding:18px 22px;background:#e9eee6;border-left:4px solid #547461;margin:28px 0}}.metrics{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:28px 0}}.metrics div{{border:1px solid var(--line);background:white;border-radius:8px;padding:20px}}.metrics strong{{display:block;font-size:34px;line-height:1.3}}.metrics span{{display:block;font-size:13px;color:var(--muted)}}.toolbar{{display:flex;align-items:end;gap:15px;flex-wrap:wrap;margin:24px 0}}.field{{flex:1;min-width:200px}}label{{display:block;font-size:13px;font-weight:650;margin-bottom:6px}}input,select,button{{font:inherit;padding:10px 12px;border:1px solid #9eafa5;border-radius:5px;background:white;color:var(--ink)}}input,select{{width:100%}}button{{cursor:pointer}}article{{background:white;border:1px solid var(--line);border-radius:9px;padding:24px;margin:16px 0;scroll-margin-top:20px}}.recordhead{{display:flex;justify-content:space-between;gap:16px;align-items:center;flex-wrap:wrap}}.badge{{font-size:12px;background:#edf0e9;padding:5px 9px;border-radius:4px}}.mono,code{{font:13px/1.6 ui-monospace,monospace}}.mono,.muted,small{{color:var(--muted)}}.trace{{border-left:3px solid var(--accent);background:#faf1e6;padding:12px 16px;margin:18px 0}}.trace span{{display:block;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.05em}}small{{display:block;margin-top:6px}}summary{{cursor:pointer;font-weight:650}}details{{border-top:1px solid var(--line);padding-top:16px}}.input-error{{color:#7e351e}}footer{{margin-top:36px;font-size:13px;color:var(--muted)}}[hidden]{{display:none!important}}@media(max-width:700px){{.metrics{{grid-template-columns:repeat(2,1fr)}}main{{padding:22px 16px}}article{{padding:20px}}}}@media print{{.toolbar{{display:none}}body{{background:white}}article{{break-inside:avoid}}}}
</style></head><body><main>
<header><div class="eyebrow">PQ Readiness Radar {safe(report['tool_version'])} / Bitcoin</div><h1>Inspect the evidence.<br>Keep the unknowns visible.</h1><p class="lede">An offline view of public-key visibility and exact key-hash links in a supplied Bitcoin output inventory.</p></header>
<div class="scope"><strong>No quantum-safety score.</strong> No category means safe, compromised or recommended to move funds. {safe(report['scope'])}</div>
<div class="metrics">{metrics}</div><p>{safe(coverage)} Total: {summary['total']} · Unsupported: {summary['unsupported']} · Invalid: {summary['invalid']} · Reuse reported: {summary['reuse_reported']}.</p>
<h2>Output evidence</h2><div class="toolbar"><div class="field"><label for="search">Search records</label><input id="search" type="search" placeholder="Record ID, template or evidence"></div><div class="field"><label for="category">Evidence category</label><select id="category"><option value="">All categories</option>{options}</select></div><button id="reset" type="button">Reset filters</button></div>
<p id="shown" role="status" aria-live="polite"></p><p id="empty" hidden>No records match these filters.</p>
{''.join(cards) or '<p>No output records supplied. An empty inventory does not establish wallet security.</p>'}
<section><h2>Privacy &amp; interpretation</h2><p>{safe(report['privacy'])}</p><ul>{limitations}</ul><p><strong>Review references:</strong> {references}</p></section>
<footer>Independent community software by Andrés Bohórquez. Synthetic demo data must not be interpreted as real holdings. No telemetry, remote scripts or external assets.</footer>
</main><script>{SCRIPT}</script></body></html>'''
