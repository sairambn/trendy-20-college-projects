const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);let d={};try{d=await r.json();}catch{}if(!r.ok)throw new Error(d.error||`HTTP ${r.status}`);return d;};
const showErr=(e)=>{let el=document.getElementById('errBanner');if(!el){el=document.createElement('div');el.id='errBanner';el.style.cssText='position:fixed;bottom:16px;right:16px;background:#991B1B;color:#fff;padding:10px 14px;border-radius:8px;font-size:.85rem;z-index:999;max-width:340px;box-shadow:0 4px 12px rgba(0,0,0,.25)';document.body.appendChild(el);}el.textContent=e.message||String(e);el.style.display='block';clearTimeout(el._t);el._t=setTimeout(()=>{el.style.display='none';},4500);};
function drawGraph(d){
  const n=d.drugs.length||1, cx=220, cy=145, r=95, pos={};
  d.drugs.forEach((x,i)=>{const a=(2*Math.PI*i/n)-Math.PI/2;pos[x.name]=[cx+r*Math.cos(a),cy+r*Math.sin(a)];});
  const edges=d.edges.filter(e=>pos[e.source]&&pos[e.target]).map(e=>{const [x1,y1]=pos[e.source],[x2,y2]=pos[e.target],col=e.severity==='CONTRAINDICATED'||e.severity==='MAJOR'?'#DC2626':'#D97706';return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="3.2"/>`;}).join('');
  const nodes=d.drugs.map(x=>{const [px,py]=pos[x.name];return `<g><circle cx="${px}" cy="${py}" r="26" fill="#0D9488" stroke="#fff" stroke-width="3"/><text x="${px}" y="${py+4}" font-size="10" fill="#fff" text-anchor="middle" font-weight="700">${esc(x.name.slice(0,9))}</text></g>`;}).join('');
  document.getElementById('graphWrap').innerHTML=`<svg viewBox="0 0 440 290" width="100%">${edges}${nodes}</svg>`;
}
function payload(){return {patient:pat.value,age:+age.value,egfr:+egfr.value,drugs:drugs.value.split(',').map(s=>s.trim()).filter(Boolean),allergies:allergies.value.split(',').map(s=>s.trim()).filter(Boolean)};}
async function check(){
  try{
    const d=await api('/api/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload())});
    scoreBox.innerHTML=`Safety Score: <b>${d.safety_score}/100</b> · Status: <span>${esc(d.status)}</span> (${d.alert_count} alerts)`;
    alertsBox.innerHTML=d.alerts.map(a=>`<div class="al ${esc(a.severity)}"><b>[${esc(a.severity)} · ${esc(a.type)}]</b> ${esc(a.message)}</div>`).join('')||'<div class="al" style="border-color:#16A34A;background:#F0FDF4">No hazardous interactions detected!</div>';
    drawGraph(d);
  }catch(e){showErr(e);}
}
async function loadRx(){
  try{
    const d=await api('/api/prescriptions');
    rxRows.innerHTML=d.prescriptions.map(r=>`<tr><td><b>${esc(r.patient)}</b></td><td>${r.age}y / ${r.egfr}</td><td>${esc(r.drugs.join(', '))}</td><td><b>${r.safety_score}/100</b></td><td>${esc(r.status)}</td><td><button class="btn ghost" data-del="${esc(r.id)}" style="padding:4px 8px;font-size:.75rem;color:#DC2626">Del</button></td></tr>`).join('');
    rxRows.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{try{await api(`/api/prescriptions/${encodeURIComponent(b.dataset.del)}`,{method:'DELETE'});await loadRx();}catch(e){showErr(e);}});
  }catch(e){showErr(e);}
}
chkBtn.onclick=check; saveBtn.onclick=async()=>{try{await api('/api/prescriptions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload())});await loadRx();}catch(e){showErr(e);}};
check(); loadRx();
