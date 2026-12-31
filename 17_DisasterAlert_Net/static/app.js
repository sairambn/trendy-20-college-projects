const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
async function calcRisk(){
  lr.textContent=rain.value; lv.textContent=river.value; lw.textContent=wind.value; ls.textContent=seis.value;
  const d=await api('/api/risk',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rainfall_mm:+rain.value,river_pct:+river.value,wind_kmh:+wind.value,seismic_mag:+seis.value})});
  alertBadge.textContent=`${d.level} (${d.composite_risk})`;
  riskOut.innerHTML=`Composite: <b>${d.composite_risk}/100</b> · Flood ${d.flood} · Cyclone ${d.cyclone} · Quake ${d.quake}`;
}
async function route(){
  const d=await api('/api/route',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({start:startSel.value,goal:goalSel.value,avoid:hzSel.value})});
  const onPath=new Set(); for(let i=0;i<d.path.length-1;i++){onPath.add(`${d.path[i]}-${d.path[i+1]}`);onPath.add(`${d.path[i+1]}-${d.path[i]}`);}
  const lines=d.edges.map(([u,v,w,hz])=>{const a=d.nodes[u],b=d.nodes[v],act=onPath.has(`${u}-${v}`),bad=hz===d.avoided_hazard;return `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="${act?'#10B981':bad?'#EF4444':'#475569'}" stroke-width="${act?4.5:bad?2.5:1.5}" ${bad&&!act?'stroke-dasharray="5 4"':''}/>`;}).join('');
  const pts=Object.entries(d.nodes).map(([k,[x,y,nm]])=>`<g><circle cx="${x}" cy="${y}" r="11" fill="${d.path.includes(k)?'#10B981':'#334155'}" stroke="#fff" stroke-width="2"/><text x="${x}" y="${y+4}" font-size="9" text-anchor="middle" fill="#fff" font-weight="700">${k}</text><text x="${x}" y="${y+23}" font-size="9" text-anchor="middle" fill="#E2E8F0">${esc(nm)}</text></g>`).join('');
  mapBox.innerHTML=`<svg viewBox="0 0 580 370" width="100%">${lines}${pts}</svg>`;
  pathOut.innerHTML=`Safest Path: <b>${d.path.join(' → ')}</b> · Risk-Adjusted Cost: <b>${d.risk_cost}</b> (Avoiding <code>${esc(d.avoided_hazard)}</code> corridors in dashed red)`;
}
async function loadAlerts(){
  const d=await api('/api/alerts');
  alertRows.innerHTML=d.alerts.map(a=>`<tr><td><b>${esc(a.title)}</b></td><td>${esc(a.avoid_hazard)}</td><td>${esc(a.level)}</td><td>${a.composite_risk}</td><td><code>${esc(a.route_path)}</code></td><td>${a.risk_cost}</td><td><button class="btn del" data-del="${a.id}">Del</button></td></tr>`).join('');
  document.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{await api(`/api/alerts/${b.dataset.del}`,{method:'DELETE'});loadAlerts();});
}
prFlood.onclick=()=>{tIn.value='Severe Flood Surge';hzSel.value='flood';rain.value=190;river.value=92;wind.value=55;seis.value=2.0;calcRisk();route();};
prCyc.onclick=()=>{tIn.value='Cyclone Landfall Alert';hzSel.value='cyclone';rain.value=140;river.value=70;wind.value=150;seis.value=2.1;calcRisk();route();};
prQuake.onclick=()=>{tIn.value='Major Seismic Tremor';hzSel.value='quake';rain.value=15;river.value=30;wind.value=25;seis.value=6.4;calcRisk();route();};
(async()=>{
  const meta=await api('/api/nodes');
  const opts=Object.entries(meta.nodes).map(([k,v])=>`<option value="${k}">${k} — ${esc(v[2])}</option>`).join('');
  startSel.innerHTML=opts; goalSel.innerHTML=opts; startSel.value='Z1'; goalSel.value='Z10';
  ['rain','river','wind','seis'].forEach(id=>document.getElementById(id).oninput=calcRisk);
  routeBtn.onclick=route; hzSel.onchange=route;
  saveBtn.onclick=async()=>{await api('/api/alerts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:tIn.value,start:startSel.value,goal:goalSel.value,avoid:hzSel.value,rainfall_mm:+rain.value,river_pct:+river.value,wind_kmh:+wind.value,seismic_mag:+seis.value})});loadAlerts();};
  calcRisk(); route(); loadAlerts();
})();
