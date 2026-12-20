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
  let offset=1;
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
    const contacts = document.createElementNS(svg.namespaceURI,'path');
    contacts.setAttribute('d',Array.from({length:13},(_,i)=>'M0 '+i*25+'h1000').join(' '));
    contacts.setAttribute('class','contacts');
    svg.append(contacts);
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
        // Give each trace a separate bend and leave space for the port labels.
        const bend=435+i*27;
        const dy=Math.sign(y-source)*Math.min(13,Math.abs(y-source)/2);
        path.setAttribute('d','M 225 '+source+' H '+(bend-25)+' Q '+bend+' '+source+' '+bend+' '+(source+dy)+
          ' V '+(y-dy)+' Q '+bend+' '+y+' '+(bend+25)+' '+y+' H 770');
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
      node.onkeydown=e=>{
        const delta={ArrowUp:-1,ArrowDown:1}[e.key];
        if(!delta)return;
        e.preventDefault();
        selectRow(Math.min(result.rows.length,Math.max(1,row.id+delta)),'#diagram');
      };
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
  function scriptFields(row){
    const root=$('segments');
    root.replaceChildren();
    const script=input.scripts.trim().split(/\r?\n/)[row.id-1].trim().toLowerCase();
    const parts=KeyLab.layout(script);
    $('byteMeta').textContent='Output '+number(row.id)+' ('+row.type.toUpperCase()+', '+script.length/2+' B)';
    $('fieldNote').textContent=parts.length ?
      (row.target?'Select a hash byte to see the same position in the comparison. Script offsets start at zero.':
        'No direct public-key hash in this template. Script offsets start at zero.') :
      'No field view for this output. Arbitrary data and invalid templates stay hidden.';
    for(const part of parts){
      const section=elem('div',undefined,part.digest?'hashField':'fieldBlock');
      const length=part.hex.length/2;
      const head=number(part.start)+(length>1?'–'+number(part.start+length-1):'');
      section.append(elem('small',head+' / '+part.label));
      if(part.digest){
        const group=elem('div',undefined,'digestBytes');
        group.setAttribute('role','group');
        group.setAttribute('aria-label','Key hash bytes');
        part.hex.match(/../g).forEach((value,i)=>{
          const item=button(value,()=>{
            const slider=$('offset');
            slider.value=i+1;
            slider.dispatchEvent(new Event('input'));
          });
          item.dataset.offset=part.start+i;
          item.setAttribute('aria-label','Byte '+(i+1)+', script offset '+(part.start+i)+', hex '+value);
          item.onkeydown=e=>{
            const next={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:19}[e.key];
            if(next===undefined)return;
            e.preventDefault();
            const dest=group.children[Math.min(19,Math.max(0,next))];
            dest.click();dest.focus({preventScroll:true});
          };
          group.append(item);
        });
        section.append(group);
      }else section.append(elem('code',part.hex));
      root.append(section);
    }
  }
  // Only show the 20-byte values already available in the active disclosure mode.
  function bytes(row) {
    const group=elem('div',undefined,'bytes');
    const candidates=[['Output',row.target,'target']];
    if(mode!=='none') candidates.push([data.providedWidth+' B',data.exact,'supplied']);
    if(mode==='equivalent') candidates.push([data.otherWidth+' B',data.equivalent,'other']);
    const tracks=elem('div',undefined,'tracks');
    tracks.setAttribute('aria-hidden','true');
    for(const [label,hash,name] of candidates){
      const line=elem('div',undefined,name);
      line.append(elem('b',label));
      for(let i=0;i<40;i+=2){
        const value=hash.slice(i,i+2);
        const same=value===row.target.slice(i,i+2);
        const cell=elem('i',undefined,same?'equal':'');
        // One column per byte, with the most significant bit at the top.
        const v=parseInt(value,16), expected=parseInt(row.target.slice(i,i+2),16);
        for(let bit=7;bit>=0;bit--){
          const punched=(v>>bit)&1, differs=((v^expected)>>bit)&1;
          cell.append(elem('span',undefined,(punched?'one':'zero')+(differs?' changed':'')));
        }
        cell.title='Byte '+(1+i/2)+' / 0x'+value;
        line.append(cell);
      }
      tracks.append(line);
    }
    const caption=elem('label','Inspect HASH160 byte','byteLabel');
    const slider=elem('input');
    slider.type='range';slider.id='offset';slider.min=1;slider.max=20;slider.value=offset;
    caption.htmlFor='offset';
    const out=elem('output');out.id='byteReadout';out.setAttribute('for','offset');
    const bits=elem('div',undefined,'bits');
    bits.id='bits';
    const binary = hex => parseInt(hex,16).toString(2).padStart(8,'0');
    function inspectBits(start) {
      bits.replaceChildren();
      const goal=binary(row.target.slice(start,start+2));
      for (const [label,hash] of candidates) {
        const digits=binary(hash.slice(start,start+2));
        const line=elem('div',undefined,'bitLine');
        let differences=0;
        line.append(elem('span',label));
        for(let j=0;j<8;j++){
          const diff=digits[j]!==goal[j];
          if(diff) differences++;
          const bit=elem('span',digits[j],diff?'different':'');
          bit.title='Bit '+(7-j)+(diff?' differs':' matches');
          bit.setAttribute('aria-hidden','true');
          line.append(bit);
        }
        const note=label==='Output'?'Base':differences+' / 8';
        line.append(elem('span',note));
        line.setAttribute('role','img');
        line.setAttribute('aria-label',label+' '+digits+', '+differences+' different bits');
        bits.append(line);
      }
    }
    function reveal(){
      const i=Number(slider.value), start=2*i-2;
      offset=i;
      inspectBits(start);
      const value=number(i)+' / 20';
      const slots=$('segments').querySelectorAll('button');
      slots.forEach((item,index)=>{
        item.setAttribute('aria-pressed',String(index===i-1));
        item.tabIndex=index===i-1?0:-1;
      });
      if(slots.length){
        const slot=slots[i-1];
        $('fieldNote').textContent='Script offset '+slot.dataset.offset+' (zero-based), HASH160 byte '+value+
          ', 0x'+slot.textContent+'. Select a byte to compare its bits.';
      }
      caption.textContent='HASH160 byte '+value;
      out.textContent=candidates.map(([label,hash])=>label+' '+hash.slice(start,start+2)).join('  /  ');
      slider.setAttribute('aria-valuetext','Byte '+value+' '+out.textContent);
      for(const line of tracks.children){
        for(const cell of line.children)cell.classList.remove('selectedByte');
        line.children[i].classList.add('selectedByte');
      }
    }
    slider.oninput=reveal;
    tracks.onclick=e=>{
      const cell=e.target.closest('i');
      if(!cell)return;
      slider.value=Array.from(cell.parentNode.children).indexOf(cell);
      reveal();
      slider.focus({preventScroll:true});
    };
    group.append(caption,tracks,slider,out,bits,elem('p',candidates.length>1 ?
      'Each column is one byte, high bit first. Orange marks a difference. A match requires all 160 bits.' :
      'Each column is one byte. Choose an encoding to compare its bits.','hint'));
    // Compare complete public hashes. Distance describes this pair of
    // strings only. It does not measure key strength or ownership.
    for(const [label,hash] of candidates.slice(1)){
      const changes=Array.from({length:20},(_,i)=>{
        const at=i*2;
        const delta=parseInt(row.target.slice(at,at+2),16)^parseInt(hash.slice(at,at+2),16);
        return delta.toString(2).replace(/0/g,'').length;
      });
      const total=changes.reduce((sum,count)=>sum+count,0);
      const note=elem('div',undefined,'distance');
      note.append(elem('span',label+' / '+total+' of 160 bits differ'));
      if(total){
        const peak=Math.max(...changes), first=changes.indexOf(peak)+1;
        const jump=button('Inspect byte '+first+' ('+peak+(peak===1?' bit)':' bits)'),()=>{
          slider.value=first;
          reveal();
          slider.focus({preventScroll:true});
        });
        jump.setAttribute('aria-label','Inspect the byte with the most differing bits for '+label+', byte '+first);
        note.append(jump);
      } else note.append(elem('strong','Full match'));
      group.append(note);
    }
    reveal();
    return group;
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
    const headline = isNew(row) ? (alt ? 'Only the '+data.otherWidth+'-byte encoding matches' : 'Exact key match') : labels[row.base];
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
      if (mode !== 'none') pair('HASH160 for supplied '+data.providedWidth+'-byte encoding', data.exact, row.match==='exact_sec');
      if (mode === 'equivalent') pair('HASH160 for alternate '+data.otherWidth+'-byte encoding',data.equivalent,alt);
    }
    if(row.target){
      panel.append(bytes(row));
      const hashes=elem('details');
      hashes.append(elem('summary','Full hashes for '+kind),fields);
      panel.append(hashes);
    }else panel.append(fields);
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
    scriptFields(result.rows[selected-1]);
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
    offset=1;
    $('key').value = $('scripts').value = $('error').textContent = '';
    for (const id of ['records','diagnosis','diagram','count','warning','byteMeta','segments','fieldNote']) $(id).replaceChildren();
    $('download').disabled = true;
    $('run').disabled = false;
    editor(true);
  }
  async function calculate(key, scripts, sample, initialByte=1) {
    const request = ++epoch;
    $('run').disabled = true;
    $('error').textContent = '';
    try {
      const next = await KeyLab.prepare(scripts,key);
      if (request !== epoch) return;
      data = next;
      input = {key,scripts,sample};
      offset=initialByte;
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
  function restore(initialByte=1) {
    $('key').value = fixture.key;
    $('scripts').value = fixture.scripts;
    calculate(fixture.key,fixture.scripts,true,initialByte);
  }
  modeButtons.forEach(b => b.addEventListener('click',()=>switchMode(b.dataset.mode)));
  $('only').addEventListener('change',ledger);
  $('example').addEventListener('click',()=>restore());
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
  // Deep links may only select a byte of the built-in public fixture.
  const first=new URLSearchParams(location.search).get('byte');
  restore(/^(?:[1-9]|1\d|20)$/.test(first)?Number(first):1);
})();
