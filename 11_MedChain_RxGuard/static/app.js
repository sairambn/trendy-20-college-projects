const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
function drawGraph(d){
  const n=d.drugs.length||1, cx=220, cy=145, r=95, pos={};
  d.drugs.forEach((x,i)=>{const a=(2*Math.PI*i/n)-Math.PI/2;pos[x.name]=[cx+r*Math.cos(a),cy+r*Math.sin(a)];});
  const edges=d.edges.map(e=>{const [x1,y1]=pos[e.source],[x2,y2]=pos[e.target],col=e.severity==='CONTRAINDICATED'||e.severity==='MAJOR'?'#DC2626':'#D97706';return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="3.2"/>`;}).join('');
  const nodes=d.drugs.map(x=>{const [px,py]=pos[x.name];return `<g><circle cx="${px}" cy="${py}" r="26" fill="#0D9488" stroke="#fff" stroke-width="3"/><text x="${px}" y="${py+4}" font-size="10" fill="#fff" text-anchor="middle" font-weight="700">${esc(x.name.slice(0,9))}</text></g>`;}).join('');
  document.getElementById('graphWrap').innerHTML=`<svg viewBox="0 0 440 290" width="100%">${edges}${nodes}</svg>`;
}
function payload(){return {patient:pat.value,age:+age.value,egfr:+egfr.value,drugs:drugs.value.split(',').map(s=>s.trim()).filter(Boolean),allergies:allergies.value.split(',').map(s=>s.trim()).filter(Boolean)};}
async function check(){
  const d=await api('/api/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload())});
  scoreBox.innerHTML=`Safety Score: <b>${d.safety_score}/100</b> · Status: <span>${esc(d.status)}</span> (${d.alert_count} alerts)`;
  alertsBox.innerHTML=d.alerts.map(a=>`<div class="al ${esc(a.severity)}"><b>[${esc(a.severity)} · ${esc(a.type)}]</b> ${esc(a.message)}</div>`).join('')||'<div class="al" style="border-color:#16A34A;background:#F0FDF4">No hazardous interactions detected!</div>';
  drawGraph(d);
}
async function loadRx(){const d=await api('/api/prescriptions');rxRows.innerHTML=d.prescriptions.map(r=>`<tr><td><b>${esc(r.patient)}</b></td><td>${r.age}y / ${r.egfr}</td><td>${esc(r.drugs.join(', '))}</td><td><b>${r.safety_score}/100</b></td><td>${esc(r.status)}</td></tr>`).join('');}
chkBtn.onclick=check; saveBtn.onclick=async()=>{await api('/api/prescriptions',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload())});loadRx();};
check(); loadRx();
