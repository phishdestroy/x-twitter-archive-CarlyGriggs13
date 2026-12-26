'use strict';
// A mirror can replace this relative path. Cross-origin hosts must allow GET from the site.
const source = 'archive/posts.jsonl.gz';
const scansOnly = archive.handle === 'Phish_Destroy';
const author = '@' + archive.handle;
const el = id => document.getElementById(id);
const fmt = n => n.toLocaleString('en-US');
const size = 18;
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
  const text = (r.text || '').replace(/https:\/\/t\.co\/\w+/g, '').trim();
  const tags = [...new Set(text.match(/#[\p{L}\p{N}_]+/gu) || [])];
  if (r.domain) {
    get('strong').textContent = r.domain.replaceAll('.', '[.]');
    get('strong').classList.add('domain');
    get('.subject span').textContent = tags.join('  ') || text;
  } else {
    get('strong').textContent = text || 'Post with a link';
    get('.subject span').textContent = 'ID ' + r.id;
  }
  if (scansOnly) {
    get('strong').textContent = label(r);
    get('.subject span').textContent = author + ' · ID ' + r.id;
    get('.kind').textContent = 'Scan';
    get('.body p').textContent = 'urlscan · ' + scanId(r);
    get('.body small').textContent = 'Alert metadata only · ' + r.created_utc;
  } else {
    get('.kind').textContent = r.type === 'post' && r.domain ? 'Report' : r.type[0].toUpperCase() + r.type.slice(1);
    get('.body p').textContent = r.text;
    get('.body small').textContent = 'ID ' + r.id + ' · ' + r.type + ' · ' + r.media_count + (r.media_count === 1 ? ' attachment on X' : ' attachments on X');
  }
  if (r.domain) get('.kind').classList.add('trace');
  const actions = get('.actions');
  if (scansOnly) {
    const shot = new URL(location.href);
    shot.hash = new URLSearchParams({view:'gallery',q:scanId(r)});
    actions.append(link('Screenshot ↗',shot.href));
  }
  if (/^https:\/\/urlscan\.io\/result\/[a-f0-9-]{36}\/$/i.test(r.urlscan))
    actions.append(link('urlscan report ↗',r.urlscan));
  actions.append(link('Original on X ↗','https://x.com/' + archive.handle + '/status/' + r.id));
  if (r.reply_to) actions.append(link('Parent on X ↗','https://x.com/i/status/' + r.reply_to));
  const share = new URL(location.href);
  share.hash = new URLSearchParams({view:'posts',q:r.id});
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
  if(view!=='gallery'||el('q').value) params.set('view',view);
  for (const id of ['q','type','from','to']) params.set(id,el(id).value);
  params.set('sort',el('order').value);
  if (page > 1) params.set('page',page);
  for (const [key,value] of [...params]) if (!value) params.delete(key);
  return params;
}
function restore() {
  const params = new URLSearchParams(location.hash.slice(1));
  changeMode(params.get('view') || (params.get('q') ? 'posts' : 'gallery'));
  for (const field of ['q','from','to','type']) el(field).value = params.get(field) || '';
  el('order').value = params.get('sort') === 'old' ? 'old' : '';
  page = Math.max(1,parseInt(params.get('page'),10)||1);
}
function chart() {
  const peakCaption = el('monthHint').textContent;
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
    column.style.setProperty('--delay',el('bars').childElementCount*9+'ms');
    if (counts[key]===peak) bar.dataset.peak='true';
    bar.append(column);
    bar.dataset.month = key;
    bar.onfocus = bar.onmouseenter = () => el('monthHint').textContent = title;
    bar.onblur = bar.onmouseleave = () => el('monthHint').textContent = peakCaption;
    bar.onclick = () => {
      const last = new Date(Date.UTC(+key.slice(0,4),+key.slice(5),0)).toISOString().slice(0,10);
      el('from').value = key+'-01' < archive.start ? archive.start : key+'-01';
      el('to').value = last > archive.end ? archive.end : last;
      search();
    };
  }
}

let view = 'gallery', domainRows, visible = [], currentShot = 0;
const modeTypes = {
  gallery: [['','All sources'],['x','X archive'],['extra','Other references']],
  posts: [...el('type').options].map(o=>[o.value,o.text]),
  domains: [['','All domains'],['repeated','Multiple mentions'],['registrar','Registrar stated']]
};
const domainFields = ['domain','records','first_mention_utc','last_mention_utc','registrar_as_posted','registered_utc_as_posted','source_post_id'];
if (scansOnly) {
  modeTypes.gallery = [['','All scans'],['domain','With domain'],['unnamed','No domain']];
  modeTypes.posts = [['','All alerts'],['domain','With domain'],['unnamed','No domain']];
  modeTypes.domains = modeTypes.domains.filter(([key]) => key !== 'registrar');
  domainFields.length = 4;
}
function updatePlaceholder() {
  const short = innerWidth < 500;
  el('q').placeholder = view==='domains' ? (short || scansOnly ? 'Domain name' : 'Domain or registrar')
    : short ? 'Domain or ID' : scansOnly ? 'Domain, post ID or scan ID' : 'Domain, keyword, #tag or ID';
}
window.matchMedia('(max-width: 499px)').addEventListener('change', updatePlaceholder);

function changeMode(mode) {
  view = Object.hasOwn(modeTypes,mode) ? mode : 'gallery';
  el('type').replaceChildren(...modeTypes[view].map(([value,title])=>new Option(title,value)));
  for (const button of el('modes').children) button.setAttribute('aria-pressed',String(button.dataset.view===view));
  el('list').className = view;
  updatePlaceholder();
  el('explain').textContent = view==='domains' ? 'Dates show the first and last post in this archive. Registration details are shown only when stated in a post. Date filters use the last mention.' :
    view==='gallery' ? 'Snapshots load from urlscan.io as you scroll. Dates refer to posts. Select an image to enlarge it.' : '';
  if (scansOnly) {
    el('explain').textContent = view==='domains'
      ? 'First and last mentions in these alerts, in UTC. Date filters use the last mention.'
      : view==='posts' ? 'Only alert dates, IDs, domains and scan links are included. Open an alert for its source.'
      : 'One image per distinct urlscan report. Dates refer to alerts. Images load from urlscan.io.';
  }
}
function element(tag,cls,text) {
  const e=document.createElement(tag);
  if(cls) e.className=cls;
  if(text!==undefined) e.textContent=text;
  return e;
}
function scanId(r) {return r.urlscan.split('/')[4];}
function png(r) {return 'https://urlscan.io/screenshots/'+scanId(r)+'.png';}
function label(r) {return r.domain ? r.domain.replaceAll('.','[.]') : 'Scan '+scanId(r).slice(0,8);}
function picture(r,full=false) {
  const wrap=element('span','picture');
  const img=element('img');
  img.alt='Archived screenshot · '+label(r);
  img.loading=full?'eager':'lazy';
  img.decoding='async';
  img.referrerPolicy='no-referrer';
  const badge=element('span','badge','urlscan');
  let local=false;
  img.onerror=()=>{
    if(!scansOnly && !local && r.id && location.hostname==='127.0.0.1') {
      local=true;
      badge.textContent='X attachment';
      img.src='attachment/'+r.id;
    } else {
      wrap.replaceChildren(element('span','unavailable','Screenshot unavailable · Open report below'));
    }
  };
  img.src=png(r);
  wrap.append(img,badge);
  return wrap;
}
function zoom(i) {
  const r=visible[i];
  if(!r) return;
  currentShot=i;
  el('zoom-image').replaceChildren(picture(r,true));
  el('zoom-title').textContent=label(r)+' · '+(i+1)+' / '+visible.length;
  el('zoom-link').href=r.urlscan;
  el('backShot').disabled=!i;
  el('nextShot').disabled=i+1===visible.length;
  if(!el('zoom').open) el('zoom').showModal();
}
function selectPosts(query) {
  changeMode('posts');
  el('q').value=query;
  el('from').value=el('to').value=el('order').value='';
  search().then(()=> {
    el('results').scrollIntoView();
    if(matches?.length===1) el('list').firstElementChild.open=true;
  });
}
function card(r,i) {
  const article=element('article','card');
  const photo=element('button','photo');
  photo.setAttribute('aria-label','Enlarge '+label(r));
  photo.append(picture(r));
  photo.onclick=()=>zoom(i);
  const info=element('div','info');
  const title=element('h3','',label(r));
  const date=element('time','',r.created_utc ? dateLabel.format(new Date(r.created_utc))+' · '+r.created_utc.slice(11,16)+' UTC' : 'Additional archive reference');
  if(r.created_utc) date.dateTime=r.created_utc;
  const tags=element('div','tags');
  const mentions=element('div','tags mentions');
  for(const word of [...new Set((r.text||'').match(/[#@][\p{L}\p{N}_]+/gu)||[])]) {
    const tag=element('button','',word);
    tag.onclick=()=>{el('q').value=word; search();};
    (word.startsWith('@')?mentions:tags).append(tag);
  }
  const actions=element('div','cardlinks');
  actions.append(link('urlscan ↗',r.urlscan),link('PNG ↗',png(r)));
  if(r.id) {
    const button=element('button','link',scansOnly?'View alert':'View post');
    button.onclick=()=>selectPosts(r.id);
    actions.append(button);
  }
  const top=element('div','cardtitle');
  const id=element('small','',r.id?'ID '+r.id:'Scan '+scanId(r));
  top.append(title,date,id);
  if(tags.childElementCount) info.append(tags);
  if(mentions.childElementCount) info.append(mentions);
  const share=element('button','link','Copy link');
  share.onclick=async()=>{
    const u=new URL(location.href);
    u.hash=new URLSearchParams({view:'gallery',q:scanId(r)});
    try {await navigator.clipboard.writeText(u.href);share.textContent='Copied';}
    catch {window.prompt('Archive link',u.href);}
  };
  actions.append(share);
  info.append(actions);
  article.append(top,photo,info);
  return article;
}
function table(rows) {
  const grid=element('table');
  const head=grid.createTHead().insertRow();
  const cols=['Domain',scansOnly?'Alerts':'Posts','First mention','Last mention','Registrar','Registered'];
  if(scansOnly) cols.length=4;
  for(const title of cols) head.append(element('th','',title));
  const body=grid.createTBody();
  for(const [name,count,first,last,registrar,created,id] of rows) {
    const tr=body.insertRow();
    const values=[name.replaceAll('.','[.]'),count,first.slice(0,10),last.slice(0,10),registrar||'—',created.slice(0,10)||'—'];
    values.slice(0,cols.length).forEach((v,i)=>{
      const cell=tr.insertCell();
      cell.dataset.label=cols[i];
      if(!i || i===4 && id) {
        const b=element('button','link',v);
        b.onclick=()=>selectPosts(i?id:name);
        cell.append(b);
      } else cell.textContent=v;
    });
  }
  return grid;
}
async function indexDomains() {
  if(domainRows) return;
  const byName=new Map();
  for(let i=0;i<archive.total;i++) {
    if(!(i%10000)) {showStatus('Grouping domain mentions…');await yieldUI();}
    const r=data(i);
    if(!r.domain) continue;
    let row=byName.get(r.domain);
    if(!row) {
      row=[r.domain,0,r.created_utc,r.created_utc,...(gallery.notes[r.domain]||['','',''])];
      byName.set(r.domain,row);
    }
    row[1]++;
    row[2]=r.created_utc;
  }
  domainRows=[...byName.values()];
}
function getRow(i,mode=view) {
  if(mode==='domains') return domainRows[i];
  if(i<0) {
    const [key,domain]=gallery.extra[-i-1];
    return {domain,urlscan:'https://urlscan.io/result/'+key+'/',text:'',created_utc:'',id:''};
  }
  return data ? data(i) : archive.preview[i];
}
function count() {return matches?.length ?? (view==='gallery'?gallery.total:archive.total);}
const originalTitle = document.title;
function render() {
  const total=count(), pages=Math.ceil(total/size);
  page=Math.max(1,Math.min(pages,page));
  const section = view==='domains'?'Domains':view==='posts'?(scansOnly?'Alerts':'Posts'):'Screenshots';
  const number = page>1 ? ' · Page '+page : '';
  document.title = view==='gallery' && page===1 ? originalTitle : section+number+' · '+author+' | PhishDestroy';
  const start=(page-1)*size;
  visible=[];
  if(view==='gallery' && !matches) {
    const seen=new Set();
    for(const r of archive.preview) {
      if(r.urlscan && !seen.has(r.urlscan)) visible.push(r);
      seen.add(r.urlscan);
    }
    visible=visible.slice(0,size);
  } else {
    for(let i=start;i<Math.min(total,start+size);i++) visible.push(getRow(matches?matches[i]:i));
  }
  if(view==='domains' && total) el('list').replaceChildren(table(visible));
  else el('list').replaceChildren(...visible.map(view==='gallery'?card:entry));
  const noun=view==='gallery'?'screenshot':view==='domains'?'domain':'record';
  el('count').textContent=fmt(total)+' '+noun+(total===1?'':'s');
  el('pager').hidden=pages<=1;
  el('pageNumber').value=page;
  el('pageNumber').max=pages||1;
  el('page').textContent='/ '+fmt(pages);
  showStatus(total?'':'No matches. Try a shorter term or reset the filters.');
  const startMonth=el('from').value.slice(0,7),endMonth=el('to').value.slice(0,7);
  for(const bar of el('bars').children) {
    const k=bar.dataset.month;
    bar.className=(startMonth && k<startMonth || endMonth && k>endMonth)?'dim':startMonth||endMonth?'selected':'';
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
    const total = count();
    el('prev').disabled = page<=1;
    el('next').disabled = page>=Math.ceil(total/size);
    el('export').disabled = !total;
  }
}
function updateHash() {
  const hash = state().toString();
  if (hash !== location.hash.slice(1)) history.pushState(null,'',location.href.split('#')[0]+(hash?'#'+hash:''));
}

function changed() {
  const params=new URLSearchParams(location.hash.slice(1));
  return ['q','type','from','to','order'].some(id=>el(id).value!==(params.get(id==='order'?'sort':id)||''));
}
async function search(target=1,reuse=false,save=true,force=false) {
  if(!el('filters').reportValidity()) return;
  const from=el('from').value,to=el('to').value;
  if(from&&to&&from>to) return showStatus('The start date must be on or before the end date.');
  const query=el('q').value.trim().toLowerCase().replaceAll('[.]','.');
  const type=el('type').value,old=el('order').value;
  if(reuse&&changed()) {reuse=false;target=1;}
  const filtered=!!(query||type||old||from||to);
  await run(async()=>{
    if(filtered||(target>1||force)||view==='domains'||(offline&&el('file').files.length)) await load();
    if(!reuse || view==='gallery'&&!matches&&(target>1||force)) {
      let found;
      if(view==='domains') {
        await indexDomains();
        found=[];
        domainRows.forEach(([name,n,,last,reg],i)=>{
          const day=last.slice(0,10);
          if(type==='registrar'&&!reg||type==='repeated'&&n<2) return;
          if(from&&day<from||to&&day>to) return;
          if(!query||name.includes(query)||reg.toLowerCase().includes(query)) found.push(i);
        });
      } else if(filtered||view==='gallery'&&(target>1||force)) {
        found=[];
        const seen=new Set();
        const start=type==='extra'?archive.total:0;
        for(let i=start;i<archive.total;i++) {
          if(!(i%8000)) {showStatus('Searching… '+Math.floor(i/archive.total*100)+'%');await yieldUI();}
          const r=data(i);
          if(scansOnly && (type==='domain'&&!r.domain || type==='unnamed'&&r.domain)) continue;
          if(view==='gallery') {
            if(!r.urlscan||seen.has(r.urlscan)) continue;
          } else if(!scansOnly&&type&&!(type==='domain'?r.domain:type==='scan'?r.urlscan:r.type===type)) continue;
          const day=r.created_utc.slice(0,10);
          if(from&&day<from||to&&day>to) continue;
          if(query&&!(r.domain.includes(query)||r.id.includes(query)||r.urlscan.toLowerCase().includes(query)||
            (r.text||'').toLowerCase().replaceAll('[.]','.').includes(query))) continue;
          if(view==='gallery') seen.add(r.urlscan);
          found.push(i);
        }
      }
      if(found&&old) found.reverse();
      if(found&&view==='gallery'&&type!=='x'&&!from&&!to) {
        gallery.extra.forEach(([key,name],i)=>{
          if(!query||key.includes(query)||name.includes(query)) found.push(-1-i);
        });
      }
      matches=found;
    }
    page=target;
    render();
    if(reuse||window.innerWidth<720&&filtered) el('results').scrollIntoView();
    if(save) updateHash();
  });
}

function csvRow(values) {
  return values.map(v => {
    let s = String(v);
    if (/^\s*[=+@-]|^\d{15,}$/.test(s)) s = "'" + s;
    return '"' + s.replaceAll('"','""') + '"';
  }).join(',')+'\r\n';
}

async function downloadCsv(mode,ext='csv') {
  el('downloads').close();
  el('formats').close();
  if(mode==='selection'&&changed()) {
    await search();
    if(changed()||!count()) return;
  }
  if(mode==='selection'&&view==='gallery'&&!matches) {
    await search(page,false,false,true);
    if(!matches) return;
  }
  run(async()=>{
    await load();
    const selection=mode==='selection';
    const format=selection?view:mode;
    if(format==='domains') await indexDomains();
    const selected=selection?matches:null;
    const total=selected?selected.length:format==='domains'?domainRows.length:archive.total;
    const fields=format==='domains'?domainFields:format==='gallery'?['domain','post_utc','post_id','urlscan','screenshot']:archive.fields;
    const chunks=ext==='csv'?['\uFEFF',csvRow(fields)]:[ext==='json'?'[\n':''];
    let buffer='';
    for(let i=0;i<total;i++) {
      if(i%4000===0) {
        showStatus('Building '+ext.toUpperCase()+'… '+Math.floor(i/total*100)+'%');
        chunks.push(new Blob([buffer]));
        buffer='';
        await yieldUI();
      }
      const r=getRow(selected?selected[i]:i,format);
      const values=format==='domains'?r.slice(0,domainFields.length):format==='gallery'?[r.domain,r.created_utc,r.id,r.urlscan,png(r)]:archive.fields.map(field=>r[field]);
      if(ext==='csv') buffer+=csvRow(values);
      else if(ext==='txt') {
        if(scansOnly&&format==='posts') buffer+=[r.created_utc,r.id,r.domain,r.urlscan].join('\t')+'\r\n';
        else if(format==='posts') buffer+=r.created_utc+' · '+r.id+'\r\n'+r.text+'\r\n\r\n';
        else buffer+=(format==='domains'?r[0]:png(r))+'\r\n';
      } else {
        if(ext==='json'&&i) buffer+=',\n';
        buffer+=JSON.stringify(Object.fromEntries(fields.map((field,k)=>[field,values[k]])))+(ext==='jsonl'?'\n':'');
      }
    }
    chunks.push(new Blob([buffer]));
    if(ext==='json') chunks.push('\n]\n');
    const a=document.createElement('a');
    a.download=archive.handle+'-'+format+(selection?'-selection':'')+'.'+ext;
    a.href=URL.createObjectURL(new Blob(chunks,{type:({csv:'text/csv',json:'application/json',jsonl:'application/x-ndjson',txt:'text/plain'})[ext]+';charset=utf-8'}));
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    showStatus(ext.toUpperCase()+' ready · '+fmt(total)+' rows');
  });
}

el('collection')?.addEventListener('click', e => {
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  const next = new URL(el('collection').href);
  const params = new URLSearchParams({view});
  if(el('q').value) params.set('q',el('q').value);
  next.hash=params;
  location.assign(next);
});
el('total').textContent = fmt(archive.total);
el('hosts').textContent = fmt(archive.domains);
el('raw').href = source;
el('raw').textContent = 'JSONL · gzip · '+(archive.bytes/1e6).toFixed(1)+' MB';
el('local').hidden = !offline;
el('file').onchange = () => { data = domainRows = undefined; search(); };
el('moreAbout').onclick = el('about').onclick = () => el('story').showModal();
el('get').onclick = () => el('downloads').showModal();
el('csv').onclick = () => downloadCsv('posts');
el('domains').onclick = () => downloadCsv('domains');
el('export').onclick=async()=>{
  if(changed()) await search();
  if(changed()||!count()) return;
  el('exportTitle').textContent=el('count').textContent;
  el('exportHint').textContent=view==='gallery'?'Includes direct screenshot links. TXT contains PNG links only.':view==='domains'?'Includes mention dates and reported registration details. TXT contains domain names only.':'Includes the complete text of matching posts. TXT includes dates and IDs.';
  if(scansOnly && view!=='gallery') el('exportHint').textContent=view==='domains'?
    'Includes counts and UTC dates. TXT contains names only.':'Includes IDs, UTC dates, domain names where available and urlscan links.';
  el('formats').showModal();
};
for(const button of document.querySelectorAll('[data-format]')) button.onclick=()=>downloadCsv('selection',button.dataset.format);
function theme(value) {
  document.documentElement.dataset.theme=value;
  const dark=value==='night';
  el('theme').setAttribute('aria-label',dark?'Use light theme':'Use dark theme');
  el('theme').querySelector('use').setAttribute('href',dark?'#sun':'#moon');
}
try {theme(localStorage.getItem('color')||'day');} catch {theme('day');}
el('theme').onclick=()=>{
  theme(document.documentElement.dataset.theme==='night'?'day':'night');
  try {localStorage.setItem('color',document.documentElement.dataset.theme);} catch {}
};
el('expand').onclick=()=>{
  el('expand').setAttribute('aria-expanded',String(el('filters').classList.toggle('expanded')));
};
for(const button of el('modes').children) button.onclick=()=>{
  changeMode(button.dataset.view);
  el('order').value='';
  search();
};
el('jump').onsubmit=e=>{e.preventDefault();search(+el('pageNumber').value,true);};
el('backShot').onclick=()=>zoom(currentShot-1);
el('nextShot').onclick=()=>zoom(currentShot+1);
el('zoom').onkeydown=e=>{
  if(e.key==='ArrowLeft') zoom(currentShot-1);
  if(e.key==='ArrowRight') zoom(currentShot+1);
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
