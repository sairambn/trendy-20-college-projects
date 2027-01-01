const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);let d={};try{d=await r.json();}catch{}if(!r.ok)throw new Error(d.error||`HTTP ${r.status}`);return d;};
const showErr=(e)=>{let el=document.getElementById('errBanner');if(!el){el=document.createElement('div');el.id='errBanner';el.style.cssText='position:fixed;bottom:16px;right:16px;background:#991B1B;color:#fff;padding:10px 14px;border-radius:8px;font-size:.85rem;z-index:999;max-width:340px;box-shadow:0 4px 12px rgba(0,0,0,.25)';document.body.appendChild(el);}el.textContent=e.message||String(e);el.style.display='block';clearTimeout(el._t);el._t=setTimeout(()=>{el.style.display='none';},4500);};
let LEVERS=[];

function drawScopeBars(s){
  const items=[['Scope 1 (Direct)',s.scope1_tco2e,'#C2410C'],['Scope 2 (Power)',s.scope2_tco2e,'#0369A1'],['Scope 3 (Value Chain)',s.scope3_tco2e,'#2E6F40']];
  const mx=Math.max(1,...items.map(i=>i[1]));
  return `<svg viewBox="0 0 600 130" width="100%">`+items.map((it,i)=>{
    const w=Math.max(4,(it[1]/mx)*360);
    return `<text x="6" y="${30+i*36}" font-size="12" fill="#1C2B1E">${it[0]}</text><rect x="160" y="${16+i*36}" width="${w}" height="20" rx="5" fill="${it[2]}"/><text x="${168+w}" y="${30+i*36}" font-size="12" font-weight="700" fill="#1C2B1E">${it[1].toFixed(2)} t</text>`;
  }).join('')+`</svg>`;
}
function drawPath(p){
  const w=600,h=185,pad=34,mx=Math.max(1,...p.map(x=>x.baseline));
  const gx=i=>pad+(i/Math.max(p.length-1,1))*(w-pad*2), gy=v=>h-pad-(v/mx)*(h-pad*2);
  return `<svg viewBox="0 0 ${w} ${h}" width="100%"><polyline fill="none" stroke="#94A3B8" stroke-width="2" stroke-dasharray="5 4" points="${p.map((x,i)=>`${gx(i)},${gy(x.baseline)}`).join(' ')}"/><polyline fill="none" stroke="#2E6F40" stroke-width="2.8" points="${p.map((x,i)=>`${gx(i)},${gy(x.projected)}`).join(' ')}"/><text x="${pad}" y="14" font-size="11" fill="#5B6B5C">-- Business as Usual | — Projected Net-Zero Trajectory</text><text x="${pad}" y="${h-8}" font-size="10" fill="#5B6B5C">${p[0].year}</text><text x="${w-pad-26}" y="${h-8}" font-size="10" fill="#5B6B5C">${p[p.length-1].year}</text></svg>`;
}
async function updatePlan(){
  const levers=[...document.querySelectorAll('.lvChk:checked')].map(x=>x.value);
  const pl=await api('/api/plan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({levers,target_year:2040})});
  document.getElementById('planSummary').innerHTML=`<b>-${pl.abated_tco2e} tCO₂e (${pl.reduction_pct}%)</b> abated · Residual: ${pl.residual_tco2e} t · Est Cost: ₹${Number(pl.total_cost_inr).toLocaleString('en-IN')}`;
  document.getElementById('pathChart').innerHTML=drawPath(pl.pathway);
}
async function load(){
  const d=await api('/api/dashboard'); const s=d.summary;
  document.getElementById('kTotal').textContent=`${s.total_tco2e} tCO₂e`;
  document.getElementById('kSplit').textContent=`${s.scope1_tco2e} / ${s.scope2_tco2e} / ${s.scope3_tco2e} t`;
  document.getElementById('kScore').textContent=`${s.esg_score}/100 (${s.esg_grade})`;
  document.getElementById('kTrees').textContent=s.trees_equivalent.toLocaleString('en-IN');
  document.getElementById('scopeChart').innerHTML=drawScopeBars(s);
  document.getElementById('pathChart').innerHTML=drawPath(d.plan.pathway);
  document.getElementById('rows').innerHTML=d.entries.map(e=>`<tr><td><span class="badge s${e.scope}">Scope ${e.scope}</span></td><td>${esc(e.facility)}</td><td>${esc(e.label)}</td><td>${e.quantity.toLocaleString()} ${esc(e.unit)}</td><td>${e.kg_per_unit} kg/${esc(e.unit)}</td><td><b>${e.tco2e.toFixed(3)}</b></td><td><button class="btn del" data-del="${e.id}">Del</button></td></tr>`).join('');
  document.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{try{await api(`/api/entries/${b.dataset.del}`,{method:'DELETE'});await load();}catch(e){showErr(e);}});
  await updatePlan();
}
document.getElementById('addForm').onsubmit=async(e)=>{e.preventDefault();try{const f=Object.fromEntries(new FormData(e.target));f.quantity=Number(f.quantity);await api('/api/entries',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(f)});await load();}catch(err){showErr(err);}};
(async()=>{
  try{
    const f=await api('/api/factors');
    document.getElementById('actSel').innerHTML=Object.entries(f.factors).map(([k,v])=>`<option value="${esc(k)}">[S${v.scope}] ${esc(v.label)} (${esc(v.unit)})</option>`).join('');
    LEVERS=f.levers;
    document.getElementById('leversBox').innerHTML=LEVERS.map((l,i)=>`<label class="lever"><input type="checkbox" class="lvChk" value="${esc(l.id)}" ${i<3?'checked':''}/> <span>${esc(l.title)} (S${l.scope}, -${l.reduction_pct}%)</span></label>`).join('');
    document.querySelectorAll('.lvChk').forEach(c=>c.onchange=()=>updatePlan().catch(showErr));
    await load();
  }catch(e){showErr(e);}
})();
