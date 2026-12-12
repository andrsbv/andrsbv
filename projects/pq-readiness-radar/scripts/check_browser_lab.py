"""Compare the browser's public-script calculation with the Python CLI model."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pqradar.bitcoin import load_json, hash160
from pqradar.bitcoin_scenario import analyze_scenario, equivalent_encoding


def cases():
    base = ROOT / 'examples/key-reveal'
    rows = load_json(base / 'inventory.json')
    key = load_json(base / 'public-keys.json')[0]
    raw = [r['scriptPubKey'] for r in rows]
    yield raw, key
    yield raw, equivalent_encoding(bytes.fromhex(key)).hex()
    yield raw, '03' + key[2:]
    multisig = '5121' + key + '51ae'
    yield raw + [multisig, '6a04deadbeef', '51', 'a914'+'11'*20+'87', '5120'+'ff'*32], key
    yield ['21'+key+'ac'] * 10 + raw, key
    yield [raw[0]] * 64, key
    # Independent SEC points and HASH160 computed through Python/OpenSSL.
    for n in range(1, 33):
        sec = bytes([2 + n % 2]) + n.to_bytes(32, 'big')
        try:
            other = equivalent_encoding(sec)
        except ValueError:
            continue
        hashes = [hash160(k).hex() for k in (sec, other)]
        yield ['0014'+h for h in hashes] + ['76a914'+h+'88ac' for h in hashes], sec.hex()


def check():
    lab = ROOT / 'scripts/lab'
    program = (lab / 'ripemd160.js').read_text() + '\n' + (lab / 'engine.js').read_text()
    program += r"""
const fs = require('node:fs');
const assert = require('node:assert/strict');
globalThis.crypto ??= require('node:crypto').webcrypto;
(async () => {
  const cases = JSON.parse(fs.readFileSync(0, 'utf8'));
  for (const [scripts, key, expected] of cases) {
    for (const script of scripts) {
      const parts = KeyLab.layout(script);
      if (!parts.length) continue;
      assert.equal(parts.map(p=>p.hex).join(''),script);
      let offset=0;
      for(const part of parts){
        assert.equal(part.start,offset);
        offset+=part.hex.length/2;
        if(part.digest){
          assert.ok(script.startsWith('0014') || script.startsWith('76a914'));
          assert.equal(part.hex.length,40);
        }
      }
    }
    const data = await KeyLab.prepare(scripts.join('\n'), key.toUpperCase());
    for (const [mode, reference] of Object.entries(expected)) {
      const view = KeyLab.project(data, mode);
      assert.deepEqual(view.rows.map(r => [r.type,r.base,r.match,r.delta]),reference.rows);
      assert.deepEqual([view.added,view.linked,view.unresolved,view.incomplete], reference.counts);
      const out = JSON.stringify(KeyLab.redacted(view));
      for (const secret of [data.exact, data.equivalent, key, ...scripts.filter(s=>s.length>20)])
        assert.equal(out.includes(secret),false);
    }
  }
  const [scripts,key] = cases[0];
  assert.equal(KeyLab.layout(scripts[0]).find(p=>p.digest).start,2);
  assert.equal(KeyLab.layout(scripts[2]).find(p=>p.digest).start,3);
  for(const script of [scripts[3],scripts[4],scripts[5],'a914'+'12'.repeat(20)+'87'])
    assert.equal(KeyLab.layout(script).some(p=>p.digest),false);
  for(const script of ['51','6a04deadbeef','5120'+'ff'.repeat(32)])
    assert.deepEqual(KeyLab.layout(script),[]);
  for (const bad of ['', 'abc', '00'.repeat(32), '02'+'ff'.repeat(32), '04'+'00'.repeat(64)])
    await assert.rejects(KeyLab.prepare(scripts[0],bad));
  for (const bad of ['', '001', 'wallet.json', '00\n\n00','00'.repeat(10001),Array(65).fill('51').join('\n')])
    await assert.rejects(KeyLab.prepare(bad,key));
  console.log(cases.length*3+' browser/CLI comparisons passed, including export redaction and invalid input checks.');
})().catch(error=>{console.error(error);process.exitCode=1});
"""
    payload = []
    for scripts, key in cases():
        expected = {}
        for mode in ('none','exact','equivalent'):
            result = analyze_scenario([{'scriptPubKey':s} for s in scripts],
                                      [] if mode == 'none' else [key],
                                      include_equivalent_encodings=mode=='equivalent')
            rows = [[r['script_type'], r['assessment'],
                     r['scenario_matches'][0]['match_kind'] if r['scenario_matches'] else None,
                     r['change']] for r in result['records']]
            expected[mode] = {'rows':rows, 'counts':[
                result['summary']['newly_linkable'], result['summary']['already_linked'],
                result['summary']['unresolved'], result['coverage']['incomplete']]}
        payload.append([scripts,key,expected])
    subprocess.run(['node','-e',program], input=json.dumps(payload), text=True, check=True)


if __name__ == '__main__':
    check()
