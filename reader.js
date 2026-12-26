'use strict';
// A mirror can replace this relative path. Cross-origin hosts must allow GET from the site.
const source = 'archive/posts.jsonl.gz';
const el = id => document.getElementById(id);
const fmt = n => n.toLocaleString('en-US');
if (innerWidth < 500) el('q').placeholder = 'Domain, text or ID';
const size = archive.preview.length;
const offline = location.protocol === 'file:';
const dateLabel = new Intl.DateTimeFormat('en-GB', {year:'numeric',month:'short',day:'numeric',timeZone:'UTC'});
const yieldUI = () => new Promise(resolve => setTimeout(resolve, 0));
let data, matches, page = 1, busy = false;

function showStatus(message = '') {
  el('status').textContent = message;
  el('status').hidden = !message;
}
function link(label, href) {
  const a = document.createElement('a');
  a.href = href;
  a.textContent = label;
  a.rel = 'noopener noreferrer';
  a.target = '_blank';
  return a;
}
function entry(r) {
  const node = el('entry').content.cloneNode(true);
  const get = selector => node.querySelector(selector);
  get('time').dateTime = r.created_utc;
  get('time').textContent = dateLabel.format(new Date(r.created_utc));
  get('.when small').textContent = r.created_utc.slice(11,16) + ' UTC';
  const text = r.text.replace(/https:\/\/t\.co\/\w+/g, '').trim();
  const tags = [...new Set(text.match(/#[\p{L}\p{N}_]+/gu) || [])];
  if (r.domain) {
    get('strong').textContent = r.domain.replaceAll('.', '[.]');
    get('strong').classList.add('domain');
    get('.subject span').textContent = tags.join('  ') || text;
  } else {
    get('strong').textContent = text || 'Post with a link';
    get('.subject span').textContent = 'ID ' + r.id;
  }
  get('.kind').textContent = r.type === 'post' && r.domain ? 'Report' : r.type[0].toUpperCase() + r.type.slice(1);
  if (r.domain) get('.kind').classList.add('trace');
  get('.body p').textContent = r.text;
  get('.body small').textContent = 'ID ' + r.id + ' · ' + r.type + ' · ' + r.media_count + (r.media_count === 1 ? ' attachment on X' : ' attachments on X');
  const actions = get('.actions');
  if (/^https:\/\/urlscan\.io\/result\/[a-f0-9-]{36}\/$/i.test(r.urlscan))
    actions.append(link('urlscan report ↗',r.urlscan));
  actions.append(link('Original on X ↗','https://x.com/CarlyGriggs13/status/' + r.id));
  if (r.reply_to) actions.append(link('Parent on X ↗','https://x.com/i/status/' + r.reply_to));
  const share = new URL(location.href);
  share.hash = new URLSearchParams({q:r.id});
  const permalink = link('Archive link ↗',share.href);
  actions.append(permalink);
  return node;
}

// Keep only UTF-8 bytes and line offsets after loading. Parse objects in small batches.
async function load() {
  if (data) return data;
  const file = el('file').files[0];
  if (offline && !file) throw Error('Choose posts.jsonl.gz above to search the full archive.');
  showStatus('Loading the archive · ' + (archive.bytes/1e6).toFixed(1) + ' MB…');
  if (!window.DecompressionStream) throw Error('This browser needs gzip support. Download JSONL from the menu or open in a recent browser.');
  const response = offline ? new Response(file) : await fetch(source);
  if (!response.ok) throw Error('Could not load the archive. Please retry.');
  const compressed = await response.arrayBuffer();
  if (crypto.subtle) {
    const digest = await crypto.subtle.digest('SHA-256',compressed);
    const hex = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2,'0')).join('');
    if (hex !== archive.sha256) throw Error('Archive checksum mismatch. Refresh or choose the original gzip file.');
  }
  const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
  const bytes = new Uint8Array(await new Response(stream).arrayBuffer());
  const offsets = new Uint32Array(archive.total + 1);
  let n = 0;
  for (let i = 0; i < bytes.length; i++) if (bytes[i] === 10) offsets[++n] = i+1;
  if (n !== archive.total || offsets[n] !== bytes.length) throw Error('Incomplete archive. Please retry.');
  const decoder = new TextDecoder();
  data = i => JSON.parse(decoder.decode(bytes.subarray(offsets[i], offsets[i+1]-1)));
  return data;
}
function state() {
  const params = new URLSearchParams();
  for (const id of ['q','type','from','to']) params.set(id,el(id).value);
  params.set('sort',el('order').value);
  if (page > 1) params.set('page',page);
  for (const [key,value] of [...params]) if (!value) params.delete(key);
  return params;
}
function restore() {
  const params = new URLSearchParams(location.hash.slice(1));
  for (const field of ['q','from','to','type']) el(field).value = params.get(field) || '';
  el('order').value = params.get('sort') === 'old' ? 'old' : '';
  page = Math.max(1,parseInt(params.get('page'),10)||1);
}
function chart() {
  const counts = archive.months, peak = Math.max(...Object.values(counts));
  for (let d = new Date(archive.start.slice(0,7)+'-01');d <= new Date(archive.end);d.setUTCMonth(d.getUTCMonth()+1)) {
    const key = d.toISOString().slice(0,7);
    const bar = document.createElement(counts[key] ? 'button' : 'i');
    el('bars').append(bar);
    if (!counts[key]) continue;
    const title = d.toLocaleDateString('en-GB',{month:'long',year:'numeric',timeZone:'UTC'}) + ' · ' + fmt(counts[key]);
    bar.title = title;
    bar.setAttribute('aria-label',title);
    const column = document.createElement('span');
    column.style.height = Math.max(4,100*counts[key]/peak)+'%';
    bar.append(column);
    bar.dataset.month = key;
    bar.onfocus = bar.onmouseenter = () => el('monthHint').textContent = title;
    bar.onblur = bar.onmouseleave = () => el('monthHint').textContent = 'Select a month to filter';
    bar.onclick = () => {
      const last = new Date(Date.UTC(+key.slice(0,4),+key.slice(5),0)).toISOString().slice(0,10);
      el('from').value = key+'-01' < archive.start ? archive.start : key+'-01';
      el('to').value = last > archive.end ? archive.end : last;
      search();
    };
  }
}
function render() {
  const total = matches ? matches.length : archive.total;
  const pages = Math.ceil(total/size);
  page = Math.max(1,Math.min(pages,page));
  const start = (page-1)*size;
  const nodes = [];
  for (let i=start; i<Math.min(total,start+size);i++) {
    nodes.push(entry(matches ? data(matches[i]) : data ? data(i) : archive.preview[i]));
  }
  el('list').replaceChildren(...nodes);
  el('count').textContent = fmt(total) + (total===1 ? ' record' : ' records');
  el('pager').hidden = pages<=1;
  el('page').textContent = fmt(page)+' / '+fmt(pages);
  el('prev').disabled = page<=1;
  el('next').disabled = page>=pages;
  el('export').disabled = !total;
  showStatus(total ? '' : 'No records found. Try a shorter term or reset the filters.');
  const startMonth = el('from').value.slice(0,7), endMonth = el('to').value.slice(0,7);
  for (const bar of el('bars').children) {
    const k = bar.dataset.month;
    bar.className = (startMonth && k < startMonth || endMonth && k > endMonth) ? 'dim' :
      startMonth || endMonth ? 'selected' : '';
  }
}
async function run(task) {
  if (busy) return;
  busy = true;
  const controls = [...document.querySelectorAll('button:not(:disabled), select, input')];
  controls.forEach(control => control.disabled = true);
  try { await task(); }
  catch (e) {
    showStatus(e.message);
    el('status').scrollIntoView({block:'center'});
    console.error(e);
  } finally {
    controls.forEach(control => control.disabled = false);
    busy = false;
    const total = matches ? matches.length : archive.total;
    el('prev').disabled = page<=1;
    el('next').disabled = page>=Math.ceil(total/size);
    el('export').disabled = !total;
  }
}
function updateHash() {
  const hash = state().toString();
  if (hash !== location.hash.slice(1)) history.pushState(null,'',hash ? '#'+hash : location.href.split('#')[0]);
}
function search(target = 1, reuse = false, save = true) {
  if (!el('filters').reportValidity()) return;
  const from = el('from').value, to = el('to').value;
  if (from && to && from > to) return showStatus('The start date must be on or before the end date.');
  const query = el('q').value.trim().toLowerCase().replaceAll('[.]','.');
  const type = el('type').value, old = el('order').value;
  const filtered = !!(query || type || old || from || to);
  if (reuse && ['q','type','from','to'].some(id => el(id).value !== (new URLSearchParams(location.hash.slice(1)).get(id) || ''))) {
    reuse = false;
    target = 1;
  }
  return run(async () => {
    if (filtered || target > 1 || (offline && el('file').files.length)) await load();
    if (!reuse) {
      let found;
      if (filtered) {
        found = [];
        for (let i=0; i<archive.total; i++) {
          if (i%5000===0) {
            showStatus('Searching… '+Math.floor(i/archive.total*100)+'%');
            await yieldUI();
          }
          const r = data(i);
          if (type && !(type==='domain' ? r.domain : type==='scan' ? r.urlscan : r.type===type)) continue;
          const day = r.created_utc.slice(0,10);
          if (from && day<from || to && day>to) continue;
          if (query && !(r.domain.includes(query) || r.id.includes(query) ||
              r.urlscan.toLowerCase().includes(query) || r.text.toLowerCase().replaceAll('[.]','.').includes(query))) continue;
          found.push(i);
        }
        if (old) found.reverse();
      }
      matches = found;
    }
    page = target;
    render();
    if (reuse || window.innerWidth < 720 && filtered) el('results').scrollIntoView();
    if (save) updateHash();
  });
}
function csvRow(values) {
  return values.map(v => {
    let s = String(v);
    if (/^\s*[=+@-]|^\d{15,}$/.test(s)) s = "'" + s;
    return '"' + s.replaceAll('"','""') + '"';
  }).join(',')+'\r\n';
}
function downloadCsv(mode) {
  el('downloads').close();
  run(async () => {
    await load();
    const selected = mode==='selection' ? matches : null;
    const total = selected ? selected.length : archive.total;
    const domains = new Map();
    const chunks = ['\uFEFF',csvRow(mode==='domains' ? ['domain','records','first_utc','last_utc'] : archive.fields)];
    let buffer = '';
    for (let i=0;i<total;i++) {
      if (i%4000===0) {
        showStatus('Building CSV… '+Math.floor(i/total*100)+'%');
        chunks.push(new Blob([buffer]));
        buffer = '';
        await yieldUI();
      }
      const r = data(selected ? selected[i] : i);
      if (mode==='domains') {
        if (!r.domain) continue;
        const dates = domains.get(r.domain) || [0,r.created_utc,r.created_utc];
        dates[0]++;
        dates[1] = r.created_utc;
        domains.set(r.domain,dates);
      } else buffer += csvRow(archive.fields.map(field=>r[field]));
    }
    chunks.push(new Blob([buffer]));
    if (mode==='domains') {
      buffer = '';
      for (const [name,dates] of domains) buffer += csvRow([name,...dates]);
      chunks.push(new Blob([buffer]));
    }
    const a = document.createElement('a');
    a.download = 'CarlyGriggs13-'+mode+'.csv';
    a.href = URL.createObjectURL(new Blob(chunks,{type:'text/csv;charset=utf-8'}));
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    showStatus('CSV ready · '+fmt(mode==='domains'?domains.size:total)+' rows');
  });
}

el('total').textContent = fmt(archive.total);
el('hosts').textContent = fmt(archive.domains);
el('raw').href = source;
el('raw').textContent = 'JSONL · gzip · '+(archive.bytes/1e6).toFixed(1)+' MB';
el('local').hidden = !offline;
el('file').onchange = () => { data = undefined; search(); };
el('about').onclick = () => el('story').showModal();
el('get').onclick = () => el('downloads').showModal();
el('csv').onclick = () => downloadCsv('posts');
el('domains').onclick = () => downloadCsv('domains');
el('export').onclick = async () => {
  const params = new URLSearchParams(location.hash.slice(1));
  if (['q','type','from','to'].some(id => el(id).value !== (params.get(id) || ''))) {
    await search();
    if (state().toString() !== location.hash.slice(1) || matches?.length === 0) return;
  }
  downloadCsv('selection');
};
el('filters').onsubmit = e => { e.preventDefault(); search(); };
for (const id of ['from','to']) {
  el(id).min = archive.start;
  el(id).max = archive.end;
}
for (const id of ['type','order']) el(id).onchange = () => search();
el('reset').onclick = () => { HTMLFormElement.prototype.reset.call(el('filters')); el('order').value=''; search(); };
el('prev').onclick = () => search(page-1,true);
el('next').onclick = () => search(page+1,true);
window.onpopstate = () => { restore(); search(page,false,false); };
chart();
restore();
search(page,false,false);
