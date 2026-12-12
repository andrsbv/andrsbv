/* Browser subset of pqradar.bitcoin_scenario. Public output scripts only. */
const KeyLab = (() => {
  const prime = (1n << 256n) - (1n << 32n) - 977n;
  const hex = bytes => Array.from(bytes, n => n.toString(16).padStart(2, '0')).join('');
  const isHex = str => /^(?:[0-9a-f]{2})+$/.test(str);
  const num = str => BigInt('0x' + str);
  const word = n => n.toString(16).padStart(64, '0');
  const modes = ['none', 'exact', 'equivalent'];
  function point(x) {
    if (x >= prime) return null;
    const rhs = (x ** 3n + 7n) % prime;
    let power = (prime + 1n) / 4n, root = 1n, base = rhs;
    while (power > 0n) {
      if (power & 1n) root = (root * base) % prime;
      base = (base * base) % prime;
      power >>= 1n;
    }
    return (root * root) % prime === rhs ? root : null;
  }
  function alternate(key) {
    if (!/^(?:0[23][0-9a-f]{64}|04[0-9a-f]{128})$/.test(key)) return null;
    const x = key.slice(2, 66);
    const y = point(num(x));
    if (y === null) return null;
    if (key.startsWith('04')) {
      const given = num(key.slice(66));
      if (given >= prime || (given !== y && given !== prime - y)) return null;
      return (given & 1n ? '03' : '02') + x;
    }
    return '04' + x + word((y & 1n) === BigInt(key[1]) % 2n ? y : prime - y);
  }
  async function hash160(sec) {
    if (!globalThis.crypto?.subtle) throw Error('SHA-256 is unavailable here. Open the HTTPS version in a current browser.');
    const bytes = Uint8Array.from(sec.match(/../g), v => parseInt(v, 16));
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    return hex(ripemd160OfDigest(digest));
  }
  function classify(script) {
    const state = (type, base, detail = {}) => ({type, base, ...detail});
    const invalid = () => state('unknown', 'invalid');
    if (/^76a914[0-9a-f]{40}88ac$/.test(script))
      return state('p2pkh', 'commitment_only', {target:script.slice(6,46)});
    if (/^0014[0-9a-f]{40}$/.test(script))
      return state('p2wpkh', 'commitment_only', {target:script.slice(4)});
    if (/^a914[0-9a-f]{40}87$/.test(script)) return state('p2sh', 'script_policy_unknown');
    if (/^0020[0-9a-f]{64}$/.test(script)) return state('p2wsh', 'script_policy_unknown');
    if (/^5120[0-9a-f]{64}$/.test(script))
      return point(num(script.slice(4))) === null ? invalid() : state('p2tr', 'key_visible');
    if (/^(?:21[0-9a-f]{66}|41[0-9a-f]{130})ac$/.test(script)) {
      const key = script.slice(2, -2);
      return alternate(key) ? state('p2pk', 'key_visible', {keys:[key]}) : invalid();
    }
    const op = i => parseInt(script.slice(i, i+2), 16);
    if (script.length >= 6 && op(0) >= 81 && op(0) <= 96 && script.endsWith('ae')) {
      const keys = [];
      let pos = 2;
      while (pos < script.length-4 && [33,65].includes(op(pos))) {
        const end = pos + 2 + 2 * op(pos);
        const key = script.slice(pos + 2, end);
        if (end > script.length || !alternate(key)) return invalid();
        keys.push(key);
        pos = end;
      }
      if (pos === script.length - 4 && keys.length <= 16 &&
          op(pos) === 80 + keys.length && op(0) <= 80 + keys.length)
        return state('bare_multisig', 'key_visible', {keys});
    }
    if (script.startsWith('6a')) return state('op_return','unspendable_template');
    return state('unknown','unsupported');
  }
  async function prepare(raw, candidate) {
    if (typeof raw !== 'string' || !raw.trim() || raw.length > 65536)
      throw Error('Enter one or more output scripts. The editor accepts up to 65,536 characters.');
    const scripts = raw.trim().toLowerCase().split(/\r?\n/).map(s => s.trim());
    if (scripts.length > 64) throw Error('The browser accepts up to 64 output scripts. Use the CLI for larger inventories.');
    const rows = scripts.map((script, i) => {
      if (!script || script.length > 20000 || !isHex(script))
        throw Error('Check output line ' + (i+1) + '. Enter one complete hex script per line, up to 10,000 bytes each.');
      return {id:i+1, ...classify(script), sources:[]};
    });
    const key = candidate.trim().toLowerCase();
    const other = alternate(key);
    if (!other) throw Error('Enter a valid public SEC key. Use 33 bytes starting with 02 or 03, or 65 bytes starting with 04.');
    const cache = new Map();
    function hashed(bytes) {
      if (!cache.has(bytes)) cache.set(bytes, hash160(bytes));
      return cache.get(bytes);
    }
    const exact = await hashed(key), equivalent = await hashed(other);
    const visible = new Map();
    for (const row of rows) {
      for (const source of new Set(row.keys ?? [])) {
        const digest = await hashed(source);
        if (!visible.has(digest)) visible.set(digest, new Set());
        visible.get(digest).add(row.id);
      }
      delete row.keys;
    }
    for (const row of rows) {
      if (!row.target) continue;
      row.sources = Array.from(visible.get(row.target) ?? []);
      if (row.sources.length) row.base = 'key_linked';
    }
    return {rows, exact, equivalent, providedWidth:key.length/2, otherWidth:other.length/2};
  }
  function project(data, mode) {
    if (!modes.includes(mode)) throw Error('Unknown comparison mode');
    const rows = data.rows.map(row => {
      const match = row.target && mode !== 'none' && row.target === data.exact ? 'exact_sec' :
        row.target && mode === 'equivalent' && row.target === data.equivalent ? 'equivalent_sec' : null;
      const delta = match && row.base === 'commitment_only' ? 'new_key_link' :
        ['invalid','unsupported','script_policy_unknown'].includes(row.base) ? 'unresolved' : 'no_new_link';
      return {...row, match, delta};
    });
    const count = (k, v) => rows.filter(r => r[k] === v).length;
    return {mode, rows, added:count('delta','new_key_link'), unresolved:count('delta','unresolved'),
      linked:count('base','key_linked'), incomplete:rows.some(r => ['invalid','unsupported'].includes(r.base))};
  }
  function redacted(result) {
    return {
      report_type:'key_reveal_browser_review', schema_version:1, mode:result.mode,
      scope:'Public script hex only. Links are conditional. No spend history, ownership or chain validation.',
      summary:{records:result.rows.length, newly_linkable:result.added, already_linked:result.linked,
        unresolved:result.unresolved, incomplete:result.incomplete},
      records:result.rows.map(({id,type,base,sources,match,delta}) => ({
        row:id, script_type:type, baseline:base, source_rows:sources, match_kind:match, change:delta
      }))
    };
  }
  // Static field boundaries for supported templates. Only the two direct
  // key-hash fields can drive the HASH160 comparison. No script is executed.
  function layout(script) {
    const parts=[];
    let cursor=0;
    function take(label,size,digest=false) {
      parts.push({label,start:cursor,hex:script.slice(2*cursor,2*(cursor+size)),digest});
      cursor+=size;
    }
    const row=classify(script);
    switch(row.type){
    case 'p2pkh':
      take('DUP',1);take('HASH160',1);take('Push 20',1);
      take('Public key hash',20,true);take('EQUALVERIFY',1);take('CHECKSIG',1);
      break;
    case 'p2wpkh':
      take('Version 0',1);take('Push 20',1);take('Public key hash',20,true);
      break;
    case 'p2sh':
      take('HASH160',1);take('Push 20',1);take('Script hash',20);take('EQUAL',1);
      break;
    case 'p2wsh':
      take('Version 0',1);take('Push 32',1);take('Script hash',32);
      break;
    case 'p2tr':
      take('Version 1',1);take('Push 32',1);take('X-only output key',32);
      break;
    case 'p2pk':
    case 'bare_multisig':
      if(row.type==='bare_multisig')take('Required signatures',1);
      for(const key of row.keys){
        take('Push '+key.length/2,1);
        take('Public key',key.length/2);
      }
      if(row.type==='bare_multisig'){
        take('Key count',1);take('CHECKMULTISIG',1);
      }else take('CHECKSIG',1);
      break;
    default:
      // Skip arbitrary data, invalid points and unknown encodings.
      return [];
    }
    if(cursor*2!==script.length)throw Error('Inconsistent output layout');
    return parts;
  }
  return {prepare, project, redacted, layout};
})();
