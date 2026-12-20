"""An offline, read-only view of the same redacted records as the CLI."""
from base64 import b64encode
from hashlib import sha256
from html import escape

from .core import Report
from .report_type import CSS as FONTS

STYLE = FONTS + """
:root{--ink:#172935;--line:#dde5ea;--paper:#f7f9fa;--signal:#a22843;--quiet:#485d6b;--mono:"DM Mono";--ui:"Work Sans"}
*{box-sizing:border-box}
body{background:var(--paper);color:var(--ink);width:min(92%,1060px);margin:0 auto;font:16px/1.52 var(--ui)}
header,nav,summary,.legend,footer{display:flex;gap:10px 20px;align-items:center;flex-wrap:wrap}
header{justify-content:space-between;padding:32px 0 16px}
h1{font:700 clamp(34px,5vw,60px)/1 var(--ui);letter-spacing:-.055em;margin:0}
header span,output,footer,small{font:14px/1.4 var(--ui)}
dt{font:14px/1.4 var(--ui)}
header span{color:var(--quiet)}
p{margin:0;color:var(--quiet);max-width:72ch}
nav{padding:18px 0;margin-top:14px;border-top:1px solid var(--ink)}
button,select{cursor:pointer;font:600 14px var(--ui);color:var(--ink);padding:9px 12px;background:white;border:1px solid var(--line)}
button[aria-pressed=true]{background:var(--ink);color:white}
button:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #a22843;outline-offset:-3px}
nav output{margin-left:auto;white-space:nowrap}
nav div{display:flex;flex-wrap:wrap}
nav{gap:10px 14px}
nav button+button{border-left:none}
label{font-size:14px}select{max-width:100%}
summary{display:grid;grid-template-columns:38px minmax(0,1fr) minmax(80px,16%) 55px 16px;cursor:pointer;padding:17px 10px;list-style:none}
summary::-webkit-details-marker{display:none}
summary:after{content:"+";text-align:right;font:22px var(--mono)}
details[open] summary:after{content:"−"}
details{border-top:1px solid var(--line)}
details[open]{background:white;border-top:2px solid var(--ink)}
summary:hover{background:#edf2f4}
#order,#hosts{color:var(--ink);background:transparent;border:0;text-decoration:underline;text-underline-offset:4px}
#hosts[aria-pressed=true]{background:var(--signal);color:white;text-decoration:none}
.focus-host [data-host]{font-weight:bold;box-shadow:inset 0 -2px var(--signal);color:var(--signal);background:#fbe6e9}
.focus-host [data-part]{color:var(--quiet)}
#guide{margin:0 0 15px;font-size:15px;color:var(--signal)}
#order[aria-pressed=true]{box-shadow:inset 0 -3px var(--signal);text-decoration:none}
nav span{font-variant-numeric:tabular-nums}
@media(max-width:430px){nav #order,nav #hosts{padding-inline:6px}select{width:100%}nav label{width:100%}}
#order[aria-pressed=true]{color:var(--signal)}
.weight{display:block;height:4px;background:#e4eaee;margin:6px 0 0 35px;max-width:165px}
.weight i{display:block;height:100%;background:var(--signal)}
.inside .sum{padding-top:13px;font-weight:700;color:var(--ink)}
summary>small{font:14px/1.2 var(--mono)}
h1{max-width:100%}
button,select{min-height:42px}
h2{font-size:18px}
code{font:15px/1.4 var(--mono);overflow-wrap:anywhere;direction:ltr;unicode-bidi:isolate}
strong{text-align:right;font:600 20px var(--mono)}
small{color:var(--quiet);display:block;margin-top:3px}
[data-state=needs_review] strong,[data-state=invalid] strong{color:var(--signal)}
.bar{display:flex;gap:1px;background:#edf2f4;height:10px;overflow:hidden}
.bar i{background:#566b79;flex-shrink:0}
[data-state=needs_review] .bar i{background:var(--signal)}
.inside{padding:0 32px 20px 68px}
dl{margin:0}
dl div{display:grid;grid-template-columns:225px minmax(0,1fr);border-top:1px dotted #abaeaf;gap:12px;padding:9px 0}
dt,dd{margin:0;overflow-wrap:anywhere}
dt b{display:inline-block;min-width:34px;font-variant-numeric:tabular-nums}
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
 dl div{display:block}dd{padding-top:8px}nav output{margin:0}.weight{margin-top:5px}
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
const hosts=document.getElementById('hosts');
hosts.onclick=()=>{
  const active=hosts.getAttribute('aria-pressed')!=='true';
  hosts.setAttribute('aria-pressed',String(active));
  document.querySelector('main').classList.toggle('focus-host',active);
  document.getElementById('guide').hidden=!active;
};
hosts.disabled=!document.querySelector('[data-host]');
const order=document.getElementById('order');
order.onclick=()=>{
  const ranked=order.getAttribute('aria-pressed')!=='true';
  order.setAttribute('aria-pressed', String(ranked));
  const sorted=ranked ? entries.slice().sort((a,b)=>Number(b.dataset.score)-Number(a.dataset.score)) : entries;
  const fragment=document.createDocumentFragment();
  for(const row of sorted)fragment.append(row);
  document.querySelector('main').append(fragment);
  redraw();
};
document.querySelector('nav').hidden=false;
redraw();
"""


def _address(report: Report) -> str:
    """Mark only the normalized host in the already defanged display string."""
    text = report.display_url
    if not report.valid or not report.host_ascii:
        return escape(text)
    host = report.host_ascii
    shown = f"[{host}]" if ":" in host else host.replace(".", "[.]")
    scheme, _, rest = text.partition("://")
    prefix = scheme + "://"
    if rest.startswith("[credentials-redacted]@"):
        prefix += "[credentials-redacted]@"
    if not text.startswith(prefix + shown):
        return escape(text)
    suffix = text[len(prefix) + len(shown):]
    return (f'<span data-part>{escape(prefix)}</span><span data-host>{escape(shown)}</span>'
            f'<span data-part>{escape(suffix)}</span>')


def _entry(index: int, report: Report, expanded: bool) -> str:
    score = str(report.score) if report.valid else "N/A"
    codes = " ".join(escape(f.code) for f in report.findings)
    # The meter and printed total use the same cap. Keep original weights below.
    marks = f'<i style="width:{report.score}%"></i>' if report.valid else ""
    lines = "".join(
        f"<div><dt><b>{f.weight:+d}</b>{escape(f.code.replace('_', ' '))}"
        f'<span class="weight" aria-hidden="true"><i style="width:{f.weight}%"></i></span></dt>'
        f'<dd>{escape(f.explanation)}</dd></div>' for f in report.findings
    )
    if lines:
        total = sum(f.weight for f in report.findings)
        note = f"Total of {total} points" if total <= 100 else f"{total} points before the cap of 100"
        body = f'<dl>{lines}</dl><p class="sum">{note}</p>'
    else:
        reason = " ".join(report.errors) or "No listed indicators. Content and behavior remain unknown."
        body = f"<p>{escape(reason)}</p>"
    return f"""<details data-score="{report.score if report.valid else -1}" data-codes="{codes}" data-state="{escape(report.assessment)}"{' open' if expanded else ''}>
<summary><small>#{index}</small>
<span><code>{_address(report)}</code><small>{escape(report.assessment.replace('_', ' '))}</small></span>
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
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; font-src data:; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'">
<title>URL Triage | Offline review</title><style>{STYLE}</style></head>
<body><header><h1>URL Triage</h1><span>Offline report</span></header>
<main><p>Expand a row to see how the score adds up. Rows keep their original numbers.
Scores stop at 100. A score of zero cannot establish safety.</p>
<nav hidden aria-label="Filter records"><div>
<button data-filter="all">All</button><button data-filter="needs_review">Review ≥ 25</button>
<button data-filter="invalid">Invalid</button></div>
<label>Indicator <select><option value="">Any</option>{options}</select></label><button id="order" type="button" aria-pressed="false">Highest score first</button>
<button id="hosts" type="button" aria-pressed="false">Highlight hosts</button>
<output aria-live="polite"></output></nav>
<p id="guide" hidden>The underline marks the destination host. Any text before the final @ belongs to the user information. Ports appear after the host.</p>
<p id="empty" hidden>No records match both filters.</p>
{entries}</main><footer>URL Triage {escape(reports[0].tool_version)}. No lookups or active links. Hostnames can still be sensitive.</footer>
<script>{SCRIPT}</script></body></html>"""
