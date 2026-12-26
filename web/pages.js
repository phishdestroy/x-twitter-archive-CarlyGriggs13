'use strict';
for(const p of document.querySelectorAll('article p')) {
  const tags=p.textContent.split(' ').filter(Boolean);
  p.replaceChildren();
  for(const tag of tags) {
    const a=document.createElement('a');
    a.href='../index.html#view=posts&q='+encodeURIComponent(tag);
    a.textContent=tag;
    if(tag.startsWith('@')) a.className='mention';
    p.append(a);
  }
}
for(const img of document.images) {
  const missing=()=>img.replaceWith('Image unavailable · Open urlscan report ↗');
  if(img.complete&&!img.naturalWidth) missing();
  else img.onerror=missing;
}
