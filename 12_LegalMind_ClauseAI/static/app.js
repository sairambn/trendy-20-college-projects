const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);let d={};try{d=await r.json();}catch{}if(!r.ok)throw new Error(d.error||`HTTP ${r.status}`);return d;};
const showErr=(e)=>{let el=document.getElementById('errBanner');if(!el){el=document.createElement('div');el.id='errBanner';el.style.cssText='position:fixed;bottom:16px;right:16px;background:#991B1B;color:#fff;padding:10px 14px;border-radius:8px;font-size:.85rem;z-index:999;max-width:340px;box-shadow:0 4px 12px rgba(0,0,0,.25);font-family:system-ui,sans-serif';document.body.appendChild(el);}el.textContent=e.message||String(e);el.style.display='block';clearTimeout(el._t);el._t=setTimeout(()=>{el.style.display='none';},4500);};
async function audit(){
  try{
    const d=await api('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:txtIn.value})});
    scoreCard.innerHTML=`Risk Score: <b>${d.risk_score}/100</b> — ${esc(d.grade)} (${d.word_count} words)`;
    findingsBox.innerHTML=d.findings.map(f=>`<div class="f ${esc(f.severity)}"><b>[${esc(f.severity)}] ${esc(f.code)}</b><br><small>"…${esc(f.excerpt)}…"</small><br><em>Redline:</em> ${esc(f.recommendation)}</div>`).join('')||'<p>No hazardous clauses flagged.</p>';
    missingBox.innerHTML=d.missing_protections.length?`<b>Missing Protections:</b> ${d.missing_protections.map(esc).join(' · ')}`:'<span style="color:#166534">All key baseline protections detected.</span>';
  }catch(e){showErr(e);}
}
async function loadAudits(){
  try{
    const d=await api('/api/audits');
    auditRows.innerHTML=d.audits.map(a=>`<tr><td><b>${esc(a.title)}</b></td><td>${a.risk_score}/100</td><td>${esc(a.grade)}</td><td>${esc(a.created_at)}</td><td><button class="btn ghost" data-del="${esc(a.id)}" style="padding:4px 8px;font-size:.75rem;color:#7F1D1D">Del</button></td></tr>`).join('');
    auditRows.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{try{await api(`/api/audits/${encodeURIComponent(b.dataset.del)}`,{method:'DELETE'});await loadAudits();}catch(e){showErr(e);}});
  }catch(e){showErr(e);}
}
scanBtn.onclick=audit;
tplBtn.onclick=async()=>{try{const t=await api('/api/templates');txtIn.value=t.templates.balanced_msa;titleIn.value='Balanced MSA Template';await audit();}catch(e){showErr(e);}};
saveBtn.onclick=async()=>{try{await api('/api/audits',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:titleIn.value,text:txtIn.value})});await loadAudits();}catch(e){showErr(e);}};
audit(); loadAudits();
