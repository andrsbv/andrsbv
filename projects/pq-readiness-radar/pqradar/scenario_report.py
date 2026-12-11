"""Self-contained conditional-evidence reports, with no public-key bytes."""
import base64
import hashlib

from .report_style import STYLE

from .bitcoin_report import LABELS, safe

CHANGES = {"new_key_link": "New conditional link", "no_new_link": "No new link in this model", "unresolved": "Unresolved"}
MATCHES = {"exact_sec": "Exact SEC bytes", "equivalent_sec": "Derived equivalent SEC encoding"}
SCRIPT = r'''const rows=[...document.querySelectorAll('article[data-change]')];
const search=document.getElementById('search'),change=document.getElementById('change');
function filter(){let n=0;const q=search.value.toLowerCase();for(const row of rows){row.hidden=!((!change.value||row.dataset.change===change.value)&&row.textContent.toLowerCase().includes(q));if(!row.hidden)n++;}document.getElementById('shown').textContent=n+' / '+rows.length+' records';document.getElementById('empty').hidden=n!==0;}
search.addEventListener('input',filter);change.addEventListener('change',filter);
document.getElementById('reset').addEventListener('click',()=>{search.value='';change.value='';filter();});filter();'''


def text_report(report):
    summary = report["summary"]
    lines = [f"Bitcoin Key-Reveal Lab / PQ Readiness Radar {report['tool_version']}",
             report["scope"], report["assumption"]["provenance"],
             f"Newly linkable: {summary['newly_linkable']} | Already visible: {summary['already_visible']} | Already linked: {summary['already_linked']} | Unresolved: {summary['unresolved']}"]
    for row in report["records"]:
        links = ", ".join(f"{m['candidate_id']} ({m['match_kind']})" for m in row["scenario_matches"])
        lines.append(f"{row['record_id']} {row['baseline_assessment']} -> {row['scenario_assessment']} [{row['change']}]" + (f" <- {links}" if links else ""))
    if report["coverage"]["incomplete"]:
        lines.append("INCOMPLETE: unsupported or invalid inventory records need review.")
    lines.extend(["Conditional matches are not verified disclosures or wallet-security verdicts.", report["privacy"]])
    return "\n".join(lines) + "\n"


def html_report(report):
    digest = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    cards = []
    for row in report["records"]:
        matches = "".join(f'<li><code>{safe(m["candidate_id"])}</code> · {safe(MATCHES[m["match_kind"]])}</li>' for m in row["scenario_matches"])
        match_text = f'<ul>{matches}</ul><p>{row["matching_candidate_count"]} candidate match(es); at most eight shown.</p>' if matches else '<p>No candidate-key match in the supported model.</p>'
        cards.append(f'''<article data-change="{safe(row['change'])}"><header><h3>{safe(row['record_id'])}</h3><span class="badge">{safe(CHANGES[row['change']])}</span></header>
<p class="meta">{safe(row['script_type'])} · local input index {row['input_index']}</p>
<div class="pair"><div><small>OBSERVED IN SUPPLIED INVENTORY</small><p>{safe(LABELS[row['baseline_assessment']])}</p></div><div><small>UNDER THE DISCLOSURE ASSUMPTION</small><p>{'Conditionally linked to a scenario key' if row['change'] == 'new_key_link' else safe(LABELS[row['baseline_assessment']])}</p></div></div>
{match_text}<details><summary>Evidence boundaries</summary><p>{safe(row['evidence'])}</p><p>{safe(row['follow_up'])}</p></details></article>''')
    summary = report["summary"]
    candidates = "".join(f'<li><code>{safe(c["candidate_id"])}</code>: {c["matching_records"]} matches, {c["newly_linkable_records"]} newly linkable records; local key input indexes {safe(c["input_indexes"])}</li>' for c in report["candidates"])
    mode = "Exact SEC bytes plus the other encoding of the same point" if report["assumption"]["include_equivalent_encodings"] else "Exact SEC bytes only"
    coverage = "INCOMPLETE: invalid or unsupported records remain." if report["coverage"]["incomplete"] else "Processed within the documented template scope."
    limitations = "".join(f'<li>{safe(item)}</li>' for item in report["limitations"])
    options = "".join(f'<option value="{key}">{value}</option>' for key, value in CHANGES.items())
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'"><meta name="referrer" content="no-referrer"><title>Bitcoin Key-Reveal Lab · Scenario report</title>
<style>{STYLE}</style></head><body><main>
<p class="eyebrow">PQ READINESS RADAR {safe(report['tool_version'])} / BITCOIN KEY-REVEAL LAB</p>
<h1>Disclosure comparison</h1><p>{safe(report['scope'])}</p>
<div class="notice"><strong>Assumed disclosure</strong><p>{safe(report['assumption']['provenance'])} Mode: {safe(mode)}.</p></div>
<div class="metrics"><div><strong>{summary['newly_linkable']}</strong><span>Newly linkable records</span></div><div><strong>{summary['already_visible']}</strong><span>Already visible</span></div><div><strong>{summary['already_linked']}</strong><span>Already linked</span></div><div><strong>{summary['unresolved']}</strong><span>Unresolved records</span></div></div>
<p>{safe(coverage)} Total: {summary['total']}. Counts describe supplied records, not balances.</p>
<h2>Assumed public keys</h2><ul>{candidates or '<li>No additional keys supplied.</li>'}</ul><p>Key bytes are omitted. Candidate IDs refer to the local key array.</p>
<h2>Compare the evidence</h2><div class="toolbar"><div><label for="search">Find record or candidate</label><input id="search" type="search" placeholder="output-0001 or key-0001"></div><div><label for="change">Scenario change</label><select id="change"><option value="">All records</option>{options}</select></div><button id="reset" type="button">Reset filters</button></div><p id="shown" role="status" aria-live="polite"></p><p id="empty" hidden>No matching records.</p>
{''.join(cards) or '<p>No output records supplied.</p>'}<section><h2>Interpretation &amp; privacy</h2><p>{safe(report['privacy'])}</p><ul>{limitations}</ul></section>
<footer>Andrés Bohórquez · MIT · Offline analysis. No telemetry or external assets. <a href="https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar">Source &amp; model</a></footer></main><script>{SCRIPT}</script></body></html>'''
