const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
async function scan(){
  const d=await api('/api/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:codeIn.value})});
  sumBox.innerHTML=`Security Score: <b>${d.security_score}/100 (Grade ${esc(d.grade)})</b> · ${d.finding_count} findings across ${d.lines_scanned} lines`;
  findBox.innerHTML=d.findings.map(f=>`<div class="f ${esc(f.severity)}"><b>L${f.line} [${esc(f.severity)} · CVSS ${f.cvss}] ${esc(f.rule)}</b> (${esc(f.owasp)})<br><code>${esc(f.code)}</code><br><small>Fix: ${esc(f.fix)}</small></div>`).join('')||'<p>No OWASP vulnerabilities flagged!</p>';
}
async function calcCvss(){
  const iv=+imp.value;
  const d=await api('/api/cvss',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({av:+av.value,ac:+ac.value,pr:+pr.value,ui:0.85,c:iv,i:iv,a:iv})});
  cvssOut.innerHTML=`CVSS v3.1 Base Score: <b>${d.base_score}</b> (${esc(d.severity)}) · Impact: ${d.impact} · Exploitability: ${d.exploitability}`;
}
scanBtn.onclick=scan; ['av','ac','pr','imp'].forEach(id=>document.getElementById(id).onchange=calcCvss);
scan(); calcCvss();
