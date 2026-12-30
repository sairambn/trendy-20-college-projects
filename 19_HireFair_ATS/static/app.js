const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function auditJd(){
  const d=await (await fetch('/api/jd',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:jdIn.value})})).json();
  jdOut.innerHTML=`<b>Inclusivity Score: ${d.inclusivity_score}/100</b> (${d.flag_count} flags)<br>`+d.flags.map(f=>`• Replace <code>${esc(f.term)}</code> → <b>${esc(f.suggestion)}</b>`).join('<br>');
}
async function auditFair(){
  const groups=[{group:'Group A',applicants:+gaA.value,selected:+gaS.value},{group:'Group B',applicants:+gbA.value,selected:+gbS.value},{group:'Group C',applicants:+gcA.value,selected:+gcS.value}];
  const d=await (await fetch('/api/fairness',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({groups})})).json();
  fairOut.innerHTML=`DI Ratio: <b>${d.disparate_impact_ratio}</b> — <span style="color:${d.passes_four_fifths?'#0F766E':'#DC2626'}">${esc(d.verdict)}</span>`;
  barChart.innerHTML=`<svg viewBox="0 0 420 120" width="100%" style="margin-top:10px">`+d.groups.map((g,i)=>`<text x="4" y="${26+i*34}" font-size="12" fill="#1E1B4B">${esc(g.group)}</text><rect x="90" y="${12+i*34}" width="${g.rate_pct*2.6}" height="20" rx="5" fill="${d.passes_four_fifths?'#0D9488':'#6D28D9'}"/><text x="${98+g.rate_pct*2.6}" y="${26+i*34}" font-size="12" font-weight="700" fill="#1E1B4B">${g.rate_pct}%</text>`).join('')+`</svg>`;
}
jdBtn.onclick=auditJd; fairBtn.onclick=auditFair; auditJd(); auditFair();
