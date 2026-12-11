"""Portable JSON, SARIF and self-contained HTML reports with escaped content."""

import hashlib
import base64
import unicodedata
from html import escape
from urllib.parse import quote

from . import __version__
from .rules import RULES
from .report_style import STYLE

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
<div class="finding-body"><div class="path">{esc(finding["file"])} · línea {esc(finding["line"])} · columna {esc(finding["column"])}</div>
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
<meta name="referrer" content="no-referrer"><title>PQ Readiness Radar · Inventario criptográfico</title><style>{STYLE}</style></head>
<body><main class="shell"><div class="nav"><span class="brand">PQ Readiness Radar</span><span class="small">v{esc(__version__)}</span><a href="https://github.com/andrsbv/andrsbv/tree/main/projects/pq-readiness-radar">GitHub ↗</a></div>
<h1>Inventario criptográfico</h1><p class="lead">Busca una llamada por su archivo, algoritmo o regla y revisa cómo se identificó.</p>
<section class="metrics" aria-label="Resumen del inventario"><div><strong>{summary['migration_candidate']}</strong><span>Migración</span></div><div><strong>{summary['context_review']}</strong><span>Revisión de uso</span></div><div><strong>{summary['pqc_candidate']}</strong><span>Integración PQC</span></div><div><strong>{coverage['scanned_files']}</strong><span>Archivos analizados</span></div></section>
<p class="notice">{esc(status)} Revisa el contexto de cada llamada antes de decidir una migración.</p>
<section aria-labelledby="inventory"><div class="section-head"><h2 id="inventory">Llamadas detectadas</h2><button id="print" type="button">Imprimir selección</button></div>
<div class="filters"><label>Buscar archivo, algoritmo o regla<input id="search" type="search" placeholder="Ej. RSA, signatures.py, PQR005"></label><label>Prioridad de revisión<select id="category"><option value="">Todos los hallazgos</option value="migration_candidate">Planificar transición</option><option value="context_review">Revisar contexto</option><option value="pqc_candidate">Verificar integración PQC</option></select></label></div>
<p id="visible-count" aria-live="polite">{summary['total']} hallazgos</p>{''.join(cards)}{empty}<p id="no-match" class="empty" hidden>No hay coincidencias con estos filtros.</p></section>
<details class="coverage"><summary>Cobertura, exclusiones y límites</summary><p>{esc(report['scope'])}</p><p>Bytes leídos: {coverage['bytes_read']}. Omitidos: {skipped}.</p><ul>{notices or '<li>Sin errores de lectura reportados.</li>'}</ul><p>Los archivos ocultos, enlaces simbólicos, dependencias instaladas y formatos no compatibles se excluyen. No es un inventario completo de la organización.</p></details>
</main><footer><div class="shell">PQ Readiness Radar · Código abierto de <a href="https://github.com/andrsbv">andrsbv</a> · El informe incluye rutas y nombres de APIs. Revisa esos datos antes de compartirlo.</div></footer><script>{_SCRIPT}</script></body></html>'''

