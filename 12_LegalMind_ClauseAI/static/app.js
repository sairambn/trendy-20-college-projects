const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
async function audit(){
  const d=await api('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:txtIn.value})});
  scoreCard.innerHTML=`Risk Score: <b>${d.risk_score}/100</b> — ${esc(d.grade)} (${d.word_count} words)`;
  findingsBox.innerHTML=d.findings.map(f=>`<div class="f ${esc(f.severity)}"><b>[${esc(f.severity)}] ${esc(f.code)}</b><br><small>"…${esc(f.excerpt)}…"</small><br><em>Redline:</em> ${esc(f.recommendation)}</div>`).join('')||'<p>No hazardous clauses flagged.</p>';
  missingBox.innerHTML=d.missing_protections.length?`<b>Missing Protections:</b> ${d.missing_protections.map(esc).join(' · ')}`:'<span style="color:#166534">All key baseline protections detected.</span>';
}
async function loadAudits(){const d=await api('/api/audits');auditRows.innerHTML=d.audits.map(a=>`<tr><td><b>${esc(a.title)}</b></td><td>${a.risk_score}/100</td><td>${esc(a.grade)}</td><td>${esc(a.created_at)}</td></tr>`).join('');}
scanBtn.onclick=audit;
tplBtn.onclick=async()=>{const t=await api('/api/templates');txtIn.value=t.templates.balanced_msa;titleIn.value='Balanced MSA Template';audit();};
saveBtn.onclick=async()=>{await api('/api/audits',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:titleIn.value,text:txtIn.value})});loadAudits();};
audit(); loadAudits();
