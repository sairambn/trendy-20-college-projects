const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
async function scan(){
  const d=await api('/api/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:codeIn.value})});
  sumBox.innerHTML=`Security Score: <b>${d.security_score}/100 (Grade ${esc(d.grade)})</b> · ${d.finding_count} findings across ${d.lines_scanned} lines`;
  findBox.innerHTML=d.findings.map(f=>`<div class="f ${esc(f.severity)}"><b>L${f.line} [${esc(f.severity)} · CVSS ${f.cvss}] ${esc(f.rule)}</b> (${esc(f.owasp)})<br><code>${esc(f.code)}</code><br><small>Fix: ${esc(f.fix)}</small></div>`).join('')||'<p style="color:#3FB950">No OWASP vulnerabilities flagged!</p>';
}
async function calcCvss(){
  const iv=+imp.value;
  const d=await api('/api/cvss',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({av:+av.value,ac:+ac.value,pr:+pr.value,ui:0.85,c:iv,i:iv,a:iv})});
  cvssOut.innerHTML=`CVSS v3.1 Base Score: <b>${d.base_score}</b> (${esc(d.severity)}) · Impact: ${d.impact} · Exploitability: ${d.exploitability}`;
}
async function loadHist(){
  const d=await api('/api/scans');
  histRows.innerHTML=d.scans.map(s=>`<tr><td><b>${esc(s.label)}</b></td><td>${s.lines_scanned}</td><td>${s.finding_count}</td><td>${s.security_score}/100</td><td><b>${esc(s.grade)}</b></td><td>${esc(s.created_at)}</td><td><button class="btn del" data-del="${s.id}">Delete</button></td></tr>`).join('');
  document.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{await api(`/api/scans/${b.dataset.del}`,{method:'DELETE'});loadHist();});
}
pVuln.onclick=()=>{lblIn.value='SQLi + Secret Audit';codeIn.value='API_KEY = "sk-live-9f8e7d6c5b4a3z2y1x0w9v8u"\ncursor.execute(f"SELECT * FROM users WHERE name=\'{u}\'")\nos.system("echo " + u)';scan();};
pXss.onclick=()=>{lblIn.value='Frontend XSS Audit';codeIn.value='function show(name){\n  el.innerHTML = "<h1>" + name + "</h1>";\n  document.write(name);\n}';scan();};
pSafe.onclick=()=>{lblIn.value='Safe Parameterized API';codeIn.value='import hashlib\ndef auth(cur, user, pw):\n  h = hashlib.sha256(pw.encode()).hexdigest()\n  cur.execute("SELECT id FROM users WHERE user=?", (user,))';scan();};
scanBtn.onclick=scan;
saveBtn.onclick=async()=>{await api('/api/scans',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({label:lblIn.value,code:codeIn.value})});await scan();await loadHist();};
['av','ac','pr','imp'].forEach(id=>document.getElementById(id).onchange=calcCvss);
scan(); calcCvss(); loadHist();
