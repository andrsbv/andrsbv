"""Portable JSON, SARIF and self-contained HTML reports with escaped content."""

import hashlib
import base64
import unicodedata
from html import escape
from urllib.parse import quote

from . import __version__
from .rules import RULES

CATEGORY_LABELS = {
    "migration_candidate": "Planificar transición",
    "context_review": "Revisar contexto",
    "pqc_candidate": "Verificar integración PQC",
}


def sarif_report(report: dict) -> dict:
    rules = sorted({r.id: r for r in RULES.values()}.values(), key=lambda r: r.id)
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "PQ Readiness Radar", "version": __version__,
                                 "informationUri": "https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar",
                                 "rules": [{"id": r.id, "shortDescription": {"text": r.algorithm},
                                            "fullDescription": {"text": r.explanation}, "helpUri": r.references[0]} for r in rules]}},
            "columnKind": "unicodeCodePoints",
            "invocations": [{"executionSuccessful": not report["coverage"]["incomplete"],
                             "toolExecutionNotifications": [{"level": "warning", "message": {"text": f"{n['file']}: {n['reason']}"}}
                                                            for n in report["coverage"]["notices"]]}],
            "results": [{"ruleId": f["rule_id"],
                         "level": "warning" if f["category"] == "migration_candidate" else "note",
                         "message": {"text": f"Candidate {f['algorithm']} use. {f['recommendation']}"},
                         "locations": [{"physicalLocation": {"artifactLocation": {"uri": quote(f["file"], safe="/")},
                                                              "region": {"startLine": f["line"], "startColumn": f["column"]}}}],
                         "properties": {"category": f["category"], "detector": f["detector"], "purpose": f["purpose"]}}
                        for f in report["findings"]],
            "properties": {"scope": report["scope"], "coverage": report["coverage"]},
        }],
    }


_STYLE = """
:root{color-scheme:light;--ink:#142c2a;--muted:#516764;--paper:#f4f6f1;--line:#d8e1d8;--green:#075b48;--lime:#def397;--orange:#8b431c;--blue:#245b9e}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.65 system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}a{color:var(--green)}button,input,select{font:inherit}button,select{cursor:pointer}button:focus-visible,input:focus-visible,select:focus-visible,a:focus-visible{outline:3px solid #2779bb;outline-offset:4px}.shell{max-width:1240px;margin:auto;padding:0 38px}header{border-bottom:1px solid var(--line);background:#fff}.nav{display:flex;justify-content:space-between;align-items:center;min-height:82px;gap:18px}.brand{font-weight:750;letter-spacing:-.6px;font-size:18px}.logo{display:inline-grid;place-items:center;width:34px;height:34px;border:1.5px solid var(--green);border-radius:50%;margin-right:10px;color:var(--green)}.small{font-size:12px;color:var(--muted)}.nav a{text-decoration:none}.hero{padding:55px 0 28px;display:grid;grid-template-columns:1.65fr 1fr;gap:60px}.eyebrow{font:700 11px/1.4 ui-monospace,monospace;text-transform:uppercase;letter-spacing:2px;color:var(--green)}h1{font-size:clamp(34px,4.5vw,58px);line-height:1.06;letter-spacing:-2px;margin:15px 0 20px;font-weight:650}h1 span{color:var(--green)}.lead{font-size:16px;color:var(--muted);max-width:600px}.scope{border-left:1px solid var(--line);padding:8px 0 8px 30px;align-self:center}.scope p{margin:0 0 16px}.tag{display:inline-block;font:600 11px/1.4 ui-monospace,monospace;letter-spacing:.2px;padding:6px 9px;border:1px solid var(--line);border-radius:4px;background:#fff}.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:16px 0 28px}.metric{padding:21px 23px;border:1px solid var(--line);border-radius:11px;background:#fff}.metric.primary{background:var(--green);color:white;border-color:var(--green)}.metric span{font-size:12px}.metric strong{display:block;font-size:38px;font-weight:600;letter-spacing:-1px;line-height:1.4}.metric small{font-size:11px;color:var(--muted)}.metric.primary small{color:#d5e8dd}.notice{border:1px solid #d7dec0;border-left:3px solid #6d8844;background:#eef2e3;padding:13px 18px;border-radius:5px;font-size:13px;margin:20px 0 30px}.section-head{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-top:36px}h2{font-size:23px;letter-spacing:-.7px;font-weight:650;margin:0}.filters{display:flex;gap:12px;margin:17px 0 18px;flex-wrap:wrap}.filters label{display:grid;gap:5px;font-size:12px;color:var(--muted)}input,select{border:1px solid #bacbc0;border-radius:6px;padding:10px 12px;background:#fff;color:var(--ink)}input{min-width:320px}#visible-count{font-size:12px;color:var(--muted)}.finding{background:#fff;border:1px solid var(--line);border-radius:10px;margin:12px 0;display:grid;grid-template-columns:220px 1fr;overflow:hidden}.finding[hidden]{display:none}.finding-meta{padding:20px 23px;background:#fafbf8;border-right:1px solid var(--line)}.finding-meta strong{display:block;font-size:17px;line-height:1.4;margin:12px 0}.pill{display:inline-block;border-radius:4px;font-size:10px;font-weight:650;padding:4px 8px;white-space:normal}.migration_candidate .pill{background:#fff0df;color:#7d3c17}.context_review .pill{background:#edf0f6;color:#405579}.pqc_candidate .pill{background:#e0f1e5;color:#1a6842}.finding-body{padding:21px 25px}.path{font:12px/1.6 ui-monospace,monospace;color:#355c54;overflow-wrap:anywhere;margin:0 0 10px}.finding-body p{margin:8px 0;font-size:13px}.finding-body details{margin-top:12px;font-size:12px;color:var(--muted)}summary{cursor:pointer;color:var(--green);font-weight:600}.api{overflow-wrap:anywhere;font-family:ui-monospace,monospace}.sources{display:flex;gap:14px;flex-wrap:wrap;margin-top:12px}.sources a{font-size:11px}.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:20px 0 45px}.step{border-top:2px solid var(--green);padding:18px 0}.step b{display:block;font-size:16px;margin-bottom:7px}.step p{font-size:13px;color:var(--muted);margin:0}.step-number{font:12px ui-monospace,monospace;color:var(--green);display:block;margin-bottom:10px}.coverage{font-size:12px;padding:16px 0;color:var(--muted);overflow-wrap:anywhere}footer{padding:24px 0 35px;border-top:1px solid var(--line);color:var(--muted);font-size:12px}.empty{padding:28px;border:1px dashed var(--line);border-radius:8px}.print{background:#fff;border:1px solid var(--line);padding:8px 15px;border-radius:5px;color:var(--green)}
@media(max-width:760px){.shell{padding:0 20px}.hero{grid-template-columns:1fr;gap:20px;padding-top:32px}.scope{border-left:0;border-top:1px solid var(--line);padding:18px 0 0}.metrics{grid-template-columns:repeat(2,1fr)}.metric{padding:15px}.finding{grid-template-columns:1fr}.finding-meta{border-right:0;border-bottom:1px solid var(--line);padding:14px 18px}.finding-meta strong{display:inline;margin:0 12px 0 0;font-size:16px}.finding-meta .small{display:inline}.finding-body{padding:16px 18px}.steps{grid-template-columns:1fr;gap:8px}input{min-width:0;width:100%}.filters label{flex:1 1 200px}.nav .small{display:none}.section-head{align-items:flex-start}h1{letter-spacing:-1px}}
@media print{header,.filters,.print{display:none}.shell{max-width:none;padding:0}.hero{padding:15px 0}.finding{break-inside:avoid}.metrics{break-inside:avoid}.finding[hidden]{display:grid}.finding-body details{display:block}body{background:white;font-size:11px}h1{font-size:32px}.steps{margin-bottom:10px}}
"""

_SCRIPT = """const query = document.getElementById('search');
const category = document.getElementById('category');
const cards = Array.from(document.querySelectorAll('.finding'));
function filter() {
  const text = query.value.toLocaleLowerCase();
  let visible = 0;
  for (const card of cards) {
    const show = (!category.value || card.dataset.category === category.value) && card.textContent.toLocaleLowerCase().includes(text);
    card.hidden = !show;
    if (show) visible++;
  }
  document.getElementById('visible-count').textContent = visible + ' de ' + cards.length + ' hallazgos';
  document.getElementById('no-match').hidden = visible > 0 || cards.length === 0;
}
query.addEventListener('input', filter);
category.addEventListener('change', filter);
document.getElementById('print').addEventListener('click', () => window.print());
filter();"""


def html_report(report: dict) -> str:
    def esc(value):
        visible = "".join(f"\\u{ord(c):04x}" if unicodedata.category(c) in {"Cc", "Cf", "Cs"} else c for c in str(value))
        return escape(visible, quote=True)
    summary = report["summary"]
    coverage = report["coverage"]
    cards = []
    for finding in report["findings"]:
        cat = finding["category"]
        links = " ".join(f'<a href="{esc(url)}" rel="noreferrer">Referencia {i + 1} ↗</a>' for i, url in enumerate(finding["references"]))
        cards.append(f'''<article class="finding {esc(cat)}" data-category="{esc(cat)}">
<div class="finding-meta"><span class="pill">{esc(CATEGORY_LABELS.get(cat, cat))}</span><strong>{esc(finding["algorithm"])}</strong><span class="small">{esc(finding["rule_id"])}</span></div>
<div class="finding-body"><div class="path">{esc(finding["file"])} · línea {esc(finding["line"])}</div>
<p>{esc(finding["explanation"])}</p><p><b>Siguiente paso.</b> {esc(finding["recommendation"])}</p>
<details><summary>Ver evidencia y fuentes</summary><p class="api">{esc(finding["matched_api"])}</p><p>Detector: {esc(finding["detector"])} · Uso: {esc(finding["purpose"])}</p><div class="sources">{links}</div></details></div></article>''')
    notices = "".join(f'<li>{esc(n["file"])}: {esc(n["reason"])}</li>' for n in coverage["notices"])
    skipped = ", ".join(f"{esc(key)}: {esc(value)}" for key, value in coverage["skipped"].items()) or "ninguno"
    status = "Se encontraron errores o límites: revisa la cobertura." if coverage["incomplete"] else "Finalizó el análisis de los archivos compatibles dentro del alcance configurado."
    script_hash = base64.b64encode(hashlib.sha256(_SCRIPT.encode()).digest()).decode()
    empty = '<p class="empty">Sin coincidencias en las reglas actuales. Esto no demuestra seguridad poscuántica.</p>' if not cards else ""
    return f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{script_hash}'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer"><title>PQ Readiness Radar · Inventario criptográfico</title><style>{_STYLE}</style></head>
<body><header><div class="shell nav"><div class="brand"><span class="logo" aria-hidden="true">Q</span>PQ Readiness Radar</div><span class="small">SOURCE DISCOVERY / v{esc(__version__)}</span><a href="https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar">GitHub ↗</a></div></header>
<main class="shell"><section class="hero"><div><div class="eyebrow">Una transición empieza con visibilidad</div><h1>Conoce tu criptografía.<br><span>Prepara lo que sigue.</span></h1><p class="lead">Un mapa de candidatos para planificar tu migración poscuántica: dónde están, qué función cumplen y qué conviene revisar primero.</p></div>
<aside class="scope"><p><span class="tag">ANÁLISIS LOCAL · SIN RED</span></p><p>Este informe identifica llamadas en código fuente. Cada resultado requiere validar su uso real y el protocolo que lo rodea.</p><span class="small">Python AST + candidatos literales JS/TS<br>Sin ejecutar el proyecto analizado.</span></aside></section>
<section class="metrics" aria-label="Resumen del inventario"><div class="metric primary"><span>Planificar transición</span><strong>{summary['migration_candidate']}</strong><small>Candidatos RSA, ECC o DH</small></div><div class="metric"><span>Revisar contexto</span><strong>{summary['context_review']}</strong><small>Cifrado simétrico y hashes</small></div><div class="metric"><span>Verificar integración PQC</span><strong>{summary['pqc_candidate']}</strong><small>El nombre no certifica seguridad</small></div><div class="metric"><span>Archivos analizados</span><strong>{coverage['scanned_files']}</strong><small>Dentro del alcance compatible</small></div></section>
<div class="notice"><b>Inventario para revisión, no certificado de seguridad.</b> Cero hallazgos no significa “quantum-proof”. {esc(status)}</div>
<section aria-labelledby="inventory"><div class="section-head"><div><div class="eyebrow">01 / Descubrimiento</div><h2 id="inventory">Inventario criptográfico</h2></div><button class="print" id="print" type="button">Imprimir informe</button></div>
<div class="filters"><label>Buscar archivo, algoritmo o regla<input id="search" type="search" placeholder="Ej. RSA, signatures.py, PQR005"></label><label>Prioridad de revisión<select id="category"><option value="">Todos los hallazgos</option value="migration_candidate">Planificar transición</option><option value="context_review">Revisar contexto</option><option value="pqc_candidate">Verificar integración PQC</option></select></label></div>
<p id="visible-count" aria-live="polite">{summary['total']} hallazgos</p>{''.join(cards)}{empty}<p id="no-match" class="empty" hidden>No hay coincidencias con estos filtros.</p></section>
<section><div class="section-head"><div><div class="eyebrow">02 / Del hallazgo al plan</div><h2>Tu siguiente conversación técnica</h2></div></div><div class="steps"><div class="step"><span class="step-number">01</span><b>Confirma el uso</b><p>Asigna un responsable. Verifica el flujo real, la dependencia y si protege confidencialidad o autentica mediante firmas.</p></div><div class="step"><span class="step-number">02</span><b>Prioriza por contexto</b><p>Considera cuánto tiempo deben seguir siendo confidenciales los datos, su exposición y las dependencias de cada sistema.</p></div><div class="step"><span class="step-number">03</span><b>Prueba la transición</b><p>Evalúa implementaciones y protocolos compatibles. Mide tamaños, latencia, fallos e interoperabilidad antes de desplegar.</p></div></div></section>
<details class="coverage"><summary>Cobertura, exclusiones y límites</summary><p>{esc(report['scope'])}</p><p>Bytes leídos: {coverage['bytes_read']}. Omitidos: {skipped}.</p><ul>{notices or '<li>Sin errores de lectura reportados.</li>'}</ul><p>Los archivos ocultos, enlaces simbólicos, dependencias instaladas y formatos no compatibles se excluyen. No es un inventario completo de la organización.</p></details>
</main><footer><div class="shell">PQ Readiness Radar · Open source por <a href="https://github.com/andrsbv">andrsbv</a> · Informes sin CDN, telemetría ni datos de código fuente.<br>Reglas orientativas; sin afiliación ni certificación de NIST. Los nombres de archivo y APIs sí aparecen en este informe.</div></footer><script>{_SCRIPT}</script></body></html>'''

