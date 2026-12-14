"""An offline, read-only view of the same redacted records as the CLI."""
from base64 import b64encode
from hashlib import sha256
from html import escape

from .core import Report

STYLE = """
:root{--ink:#202529;--line:#cdcfc7;--paper:#faf9f5;--signal:#a32213;--quiet:#535d61;--mono:Consolas,"Liberation Mono",monospace}
*{box-sizing:border-box}
body{background:var(--paper);color:var(--ink);width:min(92%,1060px);margin:0 auto;font:16px/1.52 Arial,sans-serif}
header,nav,summary,.legend,footer{display:flex;gap:10px 20px;align-items:center;flex-wrap:wrap}
header{justify-content:space-between;border-top:8px solid var(--ink);padding:25px 0 19px}
h1{font:700 clamp(36px,6vw,68px)/1 Arial,sans-serif;letter-spacing:-.07em;margin:0}
header span,output,dt,footer,small{font:13px/1.4 var(--mono)}
header span{border:2px solid var(--ink);padding:4px 10px;transform:rotate(-2deg)}
p{margin:0;color:var(--quiet);max-width:72ch}
nav{padding:18px 0;margin-top:14px;border-top:1px solid var(--ink)}
button,select{cursor:pointer;font:600 14px Arial,sans-serif;color:var(--ink);padding:9px 12px;background:white;border:1px solid var(--line)}
button[aria-pressed=true]{background:var(--ink);color:white}
button:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #a63719;outline-offset:-3px}
nav output{margin-left:auto}
nav div{display:flex;flex-wrap:wrap}
nav button+button{border-left:none}
label{font-size:14px}select{max-width:100%}
summary{display:grid;grid-template-columns:38px minmax(0,1fr) 180px 55px 16px;cursor:pointer;padding:17px 10px;list-style:none}
summary::-webkit-details-marker{display:none}
summary:after{content:"+";text-align:right;font:22px var(--mono)}
details[open] summary:after{content:"−"}
details{border-top:1px solid var(--line)}
details[open]{background:white;border-top:2px solid var(--ink)}
summary:hover{background:#f1f0e8}
h2{font-size:18px}
code{font:15px/1.4 var(--mono);overflow-wrap:anywhere;direction:ltr;unicode-bidi:isolate}
strong{text-align:right;font:600 20px var(--mono)}
small{color:var(--quiet);display:block}
[data-state=needs_review] strong,[data-state=invalid] strong{color:var(--signal)}
.bar{display:flex;gap:1px;background:#e8e8e1;height:12px;overflow:hidden}
.bar i{background:#566b79;flex-shrink:0}
[data-state=needs_review] .bar i{background:var(--signal)}
.inside{padding:0 32px 20px 68px}
dl{margin:0}
dl div{display:grid;grid-template-columns:225px minmax(0,1fr);border-top:1px dotted #abaeaf;gap:12px;padding:9px 0}
dt,dd{margin:0;overflow-wrap:anywhere}
dt b{display:inline-block;min-width:34px}
dd,.inside p{font-size:14px}
footer{padding:24px 0;border-top:2px solid var(--ink);color:var(--quiet)}
#empty{padding:18px 0}
[hidden]{display:none!important}
@media(max-width:760px){
 header{padding-top:15px}nav{gap:9px}
 nav button,select{font-size:13px;padding:9px}
 nav output{margin-left:0}
 summary{grid-template-columns:minmax(0,1fr) 44px 16px;gap:4px;padding:14px 7px}
 summary>small{grid-column:1/-1}
 .bar{grid-row:3;grid-column:1/-1;height:7px;margin-top:6px}
 code{font-size:13px}
 .inside{padding:0 9px 15px}
 dl div{display:block}dd{padding-top:4px}
}
@media print{nav{display:none}body{background:white}details{break-inside:avoid}}
"""

SCRIPT = """
const filters = document.querySelectorAll('button[data-filter]');
const entries = [...document.querySelectorAll('details')];
const indicator = document.querySelector('select');
let filter = 'all';
function redraw(){
  let count = 0;
  for(const row of entries){
    const state = filter === 'all' || row.dataset.state === filter;
    const code = !indicator.value || row.dataset.codes.split(' ').includes(indicator.value);
    row.hidden = !state || !code;
    if(!row.hidden) count++;
  }
  for(const button of filters) button.setAttribute('aria-pressed', String(button.dataset.filter === filter));
  document.querySelector('output').textContent = count+' of '+entries.length+' shown';
  document.getElementById('empty').hidden = count !== 0;
}
filters.forEach(button => button.onclick=()=>{filter=button.dataset.filter;redraw()});
indicator.onchange=redraw;
document.querySelector('nav').hidden=false;
redraw();
"""


def _entry(index: int, report: Report, expanded: bool) -> str:
    score = str(report.score) if report.valid else "N/A"
    codes = " ".join(escape(f.code) for f in report.findings)
    marks = "".join(f'<i style="width:{f.weight}%"></i>' for f in report.findings if f.weight)
    lines = "".join(
        f"<div><dt><b>{f.weight:+d}</b>{escape(f.code.replace('_', ' '))}</dt>"
        f"<dd>{escape(f.explanation)}</dd></div>" for f in report.findings
    )
    if lines:
        body = f"<dl>{lines}</dl>"
    else:
        reason = " ".join(report.errors) or "No listed indicators. Content and behavior remain unknown."
        body = f"<p>{escape(reason)}</p>"
    return f"""<details data-codes="{codes}" data-state="{escape(report.assessment)}"{' open' if expanded else ''}>
<summary><small>{index:02d}</small>
<div><code>{escape(report.display_url)}</code><small>{escape(report.assessment.replace('_', ' '))}</small></div>
<span class="bar" aria-hidden="true">{marks}</span><strong>{score}</strong></summary>
<div class="inside">{body}</div></details>"""


def render(reports: list[Report]) -> str:
    """Preserve the input order and expand the first highest-scoring record."""
    first = max(range(len(reports)), key=lambda i: reports[i].score if reports[i].valid else -1)
    entries = "\n".join(_entry(i + 1, r, i == first) for i, r in enumerate(reports))
    codes = sorted({f.code for r in reports for f in r.findings})
    options = "".join(f'<option value="{escape(c)}">{escape(c.replace("_", " "))}</option>' for c in codes)
    digest = b64encode(sha256(SCRIPT.encode("utf-8")).digest()).decode("ascii")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">
<title>URL Triage · Offline review</title><style>{STYLE}</style></head>
<body><header><h1>URL Triage</h1><span>OFFLINE COPY</span></header>
<main><p>Open a row to see how each indicator contributes to the score. Addresses are defanged.
Scores are capped at 100. A zero score cannot establish safety.</p>
<nav hidden aria-label="Filter records"><div>
<button data-filter="all">All</button><button data-filter="needs_review">Review ≥ 25</button>
<button data-filter="invalid">Invalid</button></div>
<label>Indicator <select><option value="">Any</option>{options}</select></label><output aria-live="polite"></output></nav>
<p id="empty" hidden>No records match both filters.</p>
{entries}</main><footer>URL Triage {escape(reports[0].tool_version)} · No lookups or active links. Hostnames can still be sensitive.</footer>
<script>{SCRIPT}</script></body></html>"""
