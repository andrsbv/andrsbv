(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const modeButtons = [...document.querySelectorAll('[data-mode]')];
  const labels = {
    key_visible:'Key visible', key_linked:'Existing link', commitment_only:'Key hash only',
    script_policy_unknown:'Script hash', invalid:'Invalid point', unsupported:'Unsupported',
    unspendable_template:'OP_RETURN'
  };
  const pageSize = 7;
  const number = id => String(id).padStart(2,'0');
  const shorter = digest => digest.slice(0,5) + '…' + digest.slice(-4);
  const elem = (tag, text, className) => {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (className) e.className = className;
    return e;
  };
  const button = (text, fn) => {
    const e = elem('button', text);
    e.type = 'button';
    e.addEventListener('click', fn);
    return e;
  };
  const isNew = r => r.delta === 'new_key_link';
  const accent = r => isNew(r) ? (r.match === 'exact_sec' ? 'exact' : 'alt') : r.base === 'key_linked' ? 'linked' : '';
  const verdict = r => isNew(r) ? (r.match === 'exact_sec' ? 'Exact match' : 'Other encoding') :
    r.delta === 'unresolved' ? 'Unresolved' : r.base === 'key_linked' ? 'Already linked' :
    r.base === 'unspendable_template' ? 'Excluded' : r.base === 'key_visible' ? 'Already visible' : 'No new link';
  let data, result, input, selected = 3, mode = 'equivalent', epoch = 0;
  function selectRow(id, origin) {
    selected = id;
    paint();
    const focus = document.querySelector(origin + ' [data-row="' + id + '"]');
    focus?.focus({preventScroll:true});
    if (origin === '#records' || origin === '#diagnosis') {
      $('inspector').scrollIntoView({block:'nearest'});
      $('inspector').tabIndex = -1;
      $('inspector').focus({preventScroll:true});
    }
  }
  function draw() {
    const root = $('diagram');
    const start = Math.floor((selected - 1) / pageSize) * pageSize;
    const rows = result.rows.slice(start,start+pageSize);
    const map = elem('div',undefined,'map');
    const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 1000 300');
    svg.setAttribute('preserveAspectRatio','none');
    svg.setAttribute('aria-hidden','true');
    map.append(svg);
    const activeOther = mode === 'equivalent';
    function port(y, title, hash, width, active, color) {
      const e = elem('div',undefined,'port ' + (active ? color : 'muted'));
      e.style.top = y/3 + '%';
      e.append(elem('small',title),elem('b',active ? shorter(hash) : 'Disabled'),elem('em',width+'-byte SEC'));
      map.append(e);
    }
    port(88,'Supplied key',data.exact,data.providedWidth,mode !== 'none','direct');
    port(214,'Same point',data.equivalent,data.otherWidth,activeOther,'derived');
    rows.forEach((row, i) => {
      const y = (i+.5)*300 / rows.length;
      if (isNew(row)) {
        const alt = row.match === 'equivalent_sec', source = alt ? 214 : 88;
        const path = document.createElementNS(svg.namespaceURI,'path');
        path.setAttribute('d','M 225 '+source+' C 500 '+source+' 500 '+y+' 770 '+y);
        path.setAttribute('class','wire' + (alt ? ' alt' : '') + (row.id !== selected ? ' dim' : ''));
        svg.append(path);
      }
      // Only draw a baseline link when both endpoints are on the current page.
      // Cross-page sources remain accessible in the inspector.
      for (const id of row.sources) {
        const idx = rows.findIndex(r => r.id === id);
        if (idx === -1) continue;
        const sourceY = (idx+.5)*300 / rows.length;
        const arc = document.createElementNS(svg.namespaceURI,'path');
        arc.setAttribute('d','M 700 '+sourceY+' C 500 '+sourceY+' 500 '+y+' 700 '+y);
        arc.setAttribute('class','wire existing' + ([row.id,id].includes(selected) ? '' : ' dim'));
        svg.append(arc);
      }
      const node = button('',() => selectRow(row.id,'#diagram'));
      node.className = accent(row);
      node.style.top = y/3 + '%';
      node.dataset.row = row.id;
      node.setAttribute('aria-pressed',String(row.id===selected));
      node.setAttribute('aria-label','Inspect output '+row.id+', '+row.type+', '+verdict(row));
      const type = row.type === 'bare_multisig' ? 'MULTI' : row.type === 'op_return' ? 'RETURN' : row.type.toUpperCase();
      node.append(elem('b',number(row.id)),elem('span',type));
      map.append(node);
    });
    root.replaceChildren(map);
    if (result.rows.length > pageSize) {
      const pager = elem('div',undefined,'pager');
      const prev = button('Previous',()=>selectRow(start-pageSize+1,'#diagram'));
      const next = button('Next',()=>selectRow(start+pageSize+1,'#diagram'));
      prev.disabled = !start;
      next.disabled = start+pageSize >= result.rows.length;
      pager.append(prev,elem('span',(start+1)+'–'+(start+rows.length)+' of '+result.rows.length),next);
      root.append(pager);
    }
  }
  function inspect(row) {
    $('rowNumber').textContent = number(row.id)+' / '+number(result.rows.length);
    const kind = row.type.toUpperCase();
    const alt = row.match === 'equivalent_sec';
    const panel = $('diagnosis');
    const description = {
      key_visible: row.type === 'p2tr' ? 'This output carries an x-only key. The baseline does not turn it into a SEC key.' :
        'The output itself contains public-key bytes. These contribute to the original inventory.',
      key_linked:'A matching public key was already visible in another output. This row adds zero new links.',
      script_policy_unknown:'This hash commits to a script. The browser cannot infer its signing keys from these bytes.',
      unsupported:'The script is outside the supported templates. Its status remains unknown.',
      invalid:'The public point in this script failed validation. This row is excluded from matching.',
      unspendable_template:'The script starts with OP_RETURN and is outside this signing-key inventory.',
      commitment_only: isNew(row) ? (alt ? 'Encoding the same public point a second way produces the key hash in this output.' :
        'The public key you supplied hashes to exactly the value in this output.') :
        mode === 'none' ? 'No matching key was visible in the inventory. Select a disclosure mode to test this key.' :
        'The selected encoding set has no match for this key hash. Historical disclosures remain unknown.'
    };
    const headline = isNew(row) ? (alt ? 'Same point, different bytes' : 'Exact key match') : labels[row.base];
    panel.replaceChildren(elem('h3',headline),elem('p',description[row.base]));
    const fields = elem('dl');
    function pair(label, val, highlight = false) {
      fields.append(elem('dt',label));
      const field = elem('dd');
      field.append(elem(highlight ? 'mark' : 'span',val,highlight && alt ? 'alt' : ''));
      fields.append(field);
    }
    pair('Output template',kind);
    if (row.target) {
      pair('Committed key hash',row.target,Boolean(row.match));
      if (mode !== 'none') pair('HASH160 · supplied '+data.providedWidth+'-byte encoding', data.exact, row.match==='exact_sec');
      if (mode === 'equivalent') pair('HASH160 · alternate '+data.otherWidth+'-byte encoding',data.equivalent,alt);
    }
    panel.append(fields);
    if (row.sources.length) {
      panel.append(elem('p','Previously linked to '+row.sources.map(id => '#'+number(id)).join(', '),'hint'));
      for (const source of row.sources) {
        panel.append(button('Inspect source #'+number(source),()=>selectRow(source,'#diagnosis')));
      }
    }
    if (row.base==='commitment_only' && row.target === data.equivalent && mode==='exact') {
      panel.append(button('Test the other encoding',()=>switchMode('equivalent')));
    }
    if (row.base==='key_visible') {
      const affected = result.rows.filter(r => r.sources.includes(row.id));
      panel.append(elem('p',affected.length ? 'Existing matches in '+affected.map(r => '#'+number(r.id)).join(', ')+'.' :
        'No matching direct key hashes in this inventory.','explain'));
    }
    panel.append(elem('p','A match describes public data. It cannot establish ownership or quantum safety.','hint'));
  }
  function ledger() {
    const rows = result.rows.filter(row => !$('only').checked || isNew(row));
    const list = document.createDocumentFragment();
    for (const row of rows) {
      const tr = elem('tr',undefined,row.id===selected ? 'selected' : '');
      const index = elem('td');
      const go = button('#'+number(row.id),() => selectRow(row.id,'#records'));
      go.setAttribute('aria-label','Show evidence for output '+row.id);
      go.dataset.row = row.id;
      index.append(go);
      tr.addEventListener('click',e => { if (!e.target.closest('button')) go.click(); });
      tr.append(index,elem('td',row.type.toUpperCase()),elem('td',labels[row.base]),elem('td',verdict(row),accent(row)));
      list.append(tr);
    }
    $('records').replaceChildren(list);
    $('empty').hidden = Boolean(rows.length);
  }
  function paint() {
    modeButtons.forEach(b => b.setAttribute('aria-pressed',String(mode === b.dataset.mode)));
    $('count').textContent = result.added+' new '+(result.added===1?'link':'links')+' / '+result.rows.length+(result.rows.length===1?' output':' outputs');
    $('source').textContent = input.sample ? 'Synthetic example' : 'Local inputs';
    $('warning').hidden = !result.incomplete;
    $('warning').textContent = result.incomplete ? 'Partial coverage. Some scripts are invalid or unsupported. See the ledger.' : '';
    draw();
    inspect(result.rows[selected-1]);
    ledger();
  }
  function switchMode(value) {
    if (!data) return;
    mode = value;
    result = KeyLab.project(data,mode);
    paint();
  }
  function editor(open) {
    $('editor').hidden = !open;
    $('workspace').hidden = open || !data;
    $('edit').setAttribute('aria-expanded',String(open));
    $('cancel').disabled = !data;
    if (open) $('key').focus();
  }
  function clearAll() {
    epoch++;
    data = result = input = null;
    $('key').value = $('scripts').value = $('error').textContent = '';
    for (const id of ['records','diagnosis','diagram','count','warning']) $(id).replaceChildren();
    $('download').disabled = true;
    $('run').disabled = false;
    editor(true);
  }
  async function calculate(key, scripts, sample) {
    const request = ++epoch;
    $('run').disabled = true;
    $('error').textContent = '';
    try {
      const next = await KeyLab.prepare(scripts,key);
      if (request !== epoch) return;
      data = next;
      input = {key,scripts,sample};
      selected = sample ? 3 : 1;
      $('only').checked = false;
      switchMode(sample ? 'equivalent' : mode);
      if (!sample) {
        selected = result.rows.find(isNew)?.id || 1;
        paint();
      }
      $('download').disabled = false;
      editor(false);
    } catch (error) {
      if (request === epoch) {
        $('error').textContent = error.message;
        editor(true);
      }
    } finally {
      if (request === epoch) $('run').disabled = false;
    }
  }
  function restore() {
    $('key').value = fixture.key;
    $('scripts').value = fixture.scripts;
    calculate(fixture.key,fixture.scripts,true);
  }
  modeButtons.forEach(b => b.addEventListener('click',()=>switchMode(b.dataset.mode)));
  $('only').addEventListener('change',ledger);
  $('example').addEventListener('click',restore);
  $('edit').addEventListener('click',()=>editor(true));
  $('run').addEventListener('click',()=>calculate($('key').value,$('scripts').value,false));
  $('clear').addEventListener('click',clearAll);
  $('cancel').addEventListener('click',()=>{
    if (!input) return;
    epoch++;
    $('run').disabled = false;
    $('key').value = input.key;
    $('scripts').value = input.scripts;
    $('error').textContent = '';
    editor(false);
    $('edit').focus();
  });
  for (const id of ['key','scripts']) $(id).addEventListener('input',()=>{
    epoch++;
    $('run').disabled = false;
    $('error').textContent = '';
  });
  $('download').addEventListener('click',()=>{
    if (!result) return;
    const safe = KeyLab.redacted(result);
    const blob = new Blob([JSON.stringify(safe,null,2)+'\n'],{type:'application/json'});
    const a = document.createElement('a');
    a.download = 'key-reveal-'+result.mode+'.json';
    a.href = URL.createObjectURL(blob);
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  });
  restore();
})();
