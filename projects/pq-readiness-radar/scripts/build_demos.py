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
from pqradar.bitcoin_report import html_report as bitcoin_html
from pqradar.bitcoin_scenario import analyze_scenario
from pqradar.scenario_report import html_report as scenario_html
from pqradar.report import html_report as source_html
from pqradar.scanner import scan_directory

def casebook(inventory, keys):
    """Embed the synthetic inputs and a CSP-pinned local calculator."""
    lab = ROOT / 'scripts/lab'
    sample = {'key':keys[0], 'scripts':'\n'.join(row['scriptPubKey'] for row in inventory)}
    payload = json.dumps(sample, ensure_ascii=True).replace('<', r'\u003c')
    script = "(() => {\n'use strict';\nconst fixture = " + payload + ";\n"
    for source in ('ripemd160.js', 'engine.js', 'ui.js'):
        script += (lab / source).read_text() + '\n'
    script += '})();'
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    return ((lab / 'index.html').read_text()
            .replace('@STYLE@', (lab / 'type.css').read_text() + '\n' + (lab / 'style.css').read_text())
            .replace('@VERSION@', __version__).replace('@DIGEST@', digest)
            .replace('@SCRIPT@', script))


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
        'none':analyze_scenario(inventory,load_json(fixture/'no-additional-keys.json')),
        'exact':analyze_scenario(inventory,keys),
        'equivalent':analyze_scenario(inventory,keys,include_equivalent_encodings=True),
    }
    assert [r['summary']['newly_linkable'] for r in reports.values()]==[0,2,3]
    assert all(r['summary']['total']==7 and r['summary']['unresolved']==1 and not r['coverage']['incomplete'] for r in reports.values())
    result={'key-reveal-lab.html':casebook(inventory,keys)}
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
