const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
const getGroups=()=>[{group:'Group A',applicants:+gaA.value,selected:+gaS.value},{group:'Group B',applicants:+gbA.value,selected:+gbS.value},{group:'Group C',applicants:+gcA.value,selected:+gcS.value}];
async function auditJd(){
  const d=await api('/api/jd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:jdIn.value})});
  jdOut.innerHTML=`<b>Inclusivity Score: ${d.inclusivity_score}/100</b> (${d.flag_count} flags)<br>`+(d.flags.map(f=>`• Replace <code>${esc(f.term)}</code> → <b>${esc(f.suggestion)}</b>`).join('<br>')||'No biased terms found!');
}
async function auditFair(){
  const d=await api('/api/fairness',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({groups:getGroups()})});
  fairOut.innerHTML=`DI Ratio: <b>${d.disparate_impact_ratio}</b> — <span style="color:${d.passes_four_fifths?'#0F766E':'#DC2626'}">${esc(d.verdict)}</span>`;
  barChart.innerHTML=`<svg viewBox="0 0 420 120" width="100%" style="margin-top:10px">`+d.groups.map((g,i)=>`<text x="4" y="${26+i*34}" font-size="12" fill="#1E1B4B">${esc(g.group)}</text><rect x="90" y="${12+i*34}" width="${g.rate_pct*2.6}" height="20" rx="5" fill="${d.passes_four_fifths?'#0D9488':'#6D28D9'}"/><text x="${98+g.rate_pct*2.6}" y="${26+i*34}" font-size="12" font-weight="700" fill="#1E1B4B">${g.rate_pct}%</text>`).join('')+`</svg>`;
}
async function loadAudits(){
  const d=await api('/api/audits');
  audRows.innerHTML=d.audits.map(a=>`<tr><td><b>${esc(a.drive_name)}</b></td><td>${a.inclusivity_score}/100</td><td>${a.flag_count}</td><td><b>${a.di_ratio}</b></td><td>${esc(a.verdict)}</td><td><button class="btn del" data-del="${a.id}">Del</button></td></tr>`).join('');
  document.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{await api(`/api/audits/${b.dataset.del}`,{method:'DELETE'});loadAudits();});
}
prFair.onclick=()=>{drvIn.value='Inclusive Engineering Drive';jdIn.value='We welcome collaborative software engineers experienced in Python and SQL.';gaA.value=100;gaS.value=40;gbA.value=100;gbS.value=36;gcA.value=80;gcS.value=30;auditJd();auditFair();};
prBias.onclick=()=>{drvIn.value='Biased Sales Screening';jdIn.value='Need a fearless rockstar ninja who is young and energetic with aggressive drive.';gaA.value=100;gaS.value=52;gbA.value=100;gbS.value=20;gcA.value=80;gcS.value=32;auditJd();auditFair();};
jdBtn.onclick=auditJd; fairBtn.onclick=auditFair;
saveBtn.onclick=async()=>{await api('/api/audits',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({drive_name:drvIn.value,groups:getGroups(),jd_text:jdIn.value})});auditJd();auditFair();loadAudits();};
auditJd(); auditFair(); loadAudits();
