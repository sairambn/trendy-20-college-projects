const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);let d={};try{d=await r.json();}catch{}if(!r.ok)throw new Error(d.error||`HTTP ${r.status}`);return d;};
const showErr=(e)=>{let el=document.getElementById('errBanner');if(!el){el=document.createElement('div');el.id='errBanner';el.style.cssText='position:fixed;bottom:16px;right:16px;background:#991B1B;color:#fff;padding:10px 14px;border-radius:8px;font-size:.85rem;z-index:999;max-width:340px;box-shadow:0 4px 12px rgba(0,0,0,.35)';document.body.appendChild(el);}el.textContent=e.message||String(e);el.style.display='block';clearTimeout(el._t);el._t=setTimeout(()=>{el.style.display='none';},4500);};
let mode='opt', lastData=null;
function renderMap(d){
  const order=mode==='opt'?d.opt_order:d.naive_order;
  const col=mode==='opt'?'#FACC15':'#F43F5E';
  const lines=order.slice(0,-1).map((idx,i)=>{const a=d.nodes[idx],b=d.nodes[order[i+1]];return `<line x1="${a.x*6}" y1="${a.y*4.2}" x2="${b.x*6}" y2="${b.y*4.2}" stroke="${col}" stroke-width="${mode==='opt'?3:2}" ${mode==='naive'?'stroke-dasharray="6 4"':''}/>`;}).join('');
  const grid=Array.from({length:9},(_,i)=>`<line x1="${(i+1)*60}" y1="0" x2="${(i+1)*60}" y2="420" stroke="#1E293B"/><line x1="0" y1="${(i+1)*42}" x2="600" y2="${(i+1)*42}" stroke="#1E293B"/>`).join('');
  const dots=d.nodes.map((n,i)=>`<g><circle cx="${n.x*6}" cy="${n.y*4.2}" r="${n.stop_type==='depot'?10:7}" fill="${n.stop_type==='depot'?'#22D3EE':'#10B981'}" stroke="#090F1A" stroke-width="2"/><text x="${n.x*6+10}" y="${n.y*4.2+4}" font-size="11" fill="#E2E8F0">${esc(n.name)}</text></g>`).join('');
  document.getElementById('mapWrap').innerHTML=`<svg id="citySvg" viewBox="0 0 600 420" width="100%">${grid}${lines}${dots}</svg>`;
  document.getElementById('citySvg').onclick=(e)=>{const rect=e.currentTarget.getBoundingClientRect();document.getElementById('inX').value=Math.round(((e.clientX-rect.left)/rect.width)*100);document.getElementById('inY').value=Math.round(((e.clientY-rect.top)/rect.height)*100);};
}
async function load(){
  const d=await api('/api/optimize'); lastData=d;
  document.getElementById('kDist').textContent=`${d.naive_km} → ${d.opt_km} km`;
  document.getElementById('kSave').textContent=`-${d.saved_km} km (${d.savings_pct}%)`;
  document.getElementById('kCost').textContent=`${d.fuel_saved_l} L · ₹${d.cost_saved_inr}`;
  document.getElementById('kCo2').textContent=`-${d.co2_saved_kg} kg · ${d.swaps} swaps`;
  renderMap(d);
  document.getElementById('manifest').innerHTML=d.manifest.slice(0,-1).map((s)=>`<li><span><b>${esc(s.name)}</b> (${s.demand_kg} kg)</span>${s.stop_type!=='depot'?`<button class="del" data-del="${s.id}">×</button>`:'<small style="color:#22D3EE">DEPOT</small>'}</li>`).join('');
  document.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{try{await api(`/api/stops/${b.dataset.del}`,{method:'DELETE'});await load();}catch(e){showErr(e);}});
}
document.getElementById('toggleMode').onclick=()=>{mode=mode==='opt'?'naive':'opt';document.getElementById('toggleMode').textContent=`Showing: ${mode==='opt'?'Optimized 2-opt':'Naive Order'}`;if(lastData)renderMap(lastData);};
document.getElementById('stopForm').onsubmit=async(e)=>{e.preventDefault();try{const f=Object.fromEntries(new FormData(e.target));for(const k of ['x','y','demand_kg'])f[k]=Number(f[k]);await api('/api/stops',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(f)});e.target.name.value='';await load();}catch(err){showErr(err);}};
load().catch(showErr);
