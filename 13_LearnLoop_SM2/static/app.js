const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);let d={};try{d=await r.json();}catch{}if(!r.ok)throw new Error(d.error||`HTTP ${r.status}`);return d;};
const showErr=(e)=>{let el=document.getElementById('errBanner');if(!el){el=document.createElement('div');el.id='errBanner';el.style.cssText='position:fixed;bottom:16px;right:16px;background:#991B1B;color:#fff;padding:10px 14px;border-radius:8px;font-size:.85rem;z-index:999;max-width:340px;box-shadow:0 4px 12px rgba(0,0,0,.25)';document.body.appendChild(el);}el.textContent=e.message||String(e);el.style.display='block';clearTimeout(el._t);el._t=setTimeout(()=>{el.style.display='none';},4500);};
let cards=[], cur=null;
function drawCurve(c){
  const w=480,h=150,p=28;
  const x=i=>p+(i/Math.max(c.length-1,1))*(w-p*2), y=v=>h-p-(v/100)*(h-p*2);
  curveChart.innerHTML=`<svg viewBox="0 0 ${w} ${h}" width="100%"><polyline fill="none" stroke="#4338CA" stroke-width="2.6" points="${c.map((d,i)=>`${x(i)},${y(d.retention_pct)}`).join(' ')}"/><text x="${p}" y="${h-6}" font-size="10" fill="#64748B">Day 0 (100%)</text><text x="${w-p-44}" y="${h-6}" font-size="10" fill="#64748B">Day 30</text></svg>`;
}
function showNext(){
  cur=cards[0]||null;
  if(!cur){cTopic.textContent='EMPTY DECK';cFront.textContent='Add cards to start studying!';cBack.textContent='';cBack.classList.add('hidden');rateBtns.classList.add('hidden');flipBtn.classList.add('hidden');return;}
  cTopic.textContent=`${cur.topic} · BKT Mastery ${Math.round(cur.mastery*100)}%`;
  cFront.textContent=cur.front; cBack.textContent=cur.back;
  cBack.classList.add('hidden'); rateBtns.classList.add('hidden'); flipBtn.classList.remove('hidden');
}
async function load(){
  try{
    const d=await api('/api/cards'); cards=d.cards; avgM.textContent=`${d.avg_mastery_pct}%`; drawCurve(d.curve);
    deckRows.innerHTML=cards.map(c=>`<tr><td><b>${esc(c.topic)}</b></td><td>${esc(c.front)}</td><td>${c.reps}</td><td>${c.interval_days}d</td><td>${c.ease}</td><td><span class="bar"><i style="width:${Math.round(c.mastery*100)}%"></i></span> ${Math.round(c.mastery*100)}%</td><td><button class="btn" data-del="${esc(c.id)}" style="padding:4px 8px;font-size:.75rem;background:#FEE2E2;color:#991B1B">Del</button></td></tr>`).join('');
    deckRows.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{try{await api(`/api/cards/${encodeURIComponent(b.dataset.del)}`,{method:'DELETE'});await load();}catch(e){showErr(e);}});
    showNext();
  }catch(e){showErr(e);}
}
flipBtn.onclick=()=>{cBack.classList.remove('hidden');rateBtns.classList.remove('hidden');flipBtn.classList.add('hidden');};
document.querySelectorAll('[data-q]').forEach(b=>b.onclick=async()=>{if(!cur)return;try{await api('/api/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:cur.id,quality:+b.dataset.q})});await load();}catch(e){showErr(e);}});
addForm.onsubmit=async(e)=>{e.preventDefault();try{const f=Object.fromEntries(new FormData(e.target));await api('/api/cards',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(f)});e.target.reset();await load();}catch(err){showErr(err);}};
load();
