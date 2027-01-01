const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);let d={};try{d=await r.json();}catch{}if(!r.ok)throw new Error(d.error||`HTTP ${r.status}`);return d;};
const showErr=(e)=>{let el=document.getElementById('errBanner');if(!el){el=document.createElement('div');el.id='errBanner';el.style.cssText='position:fixed;bottom:16px;right:16px;background:#991B1B;color:#fff;padding:10px 14px;border-radius:8px;font-size:.85rem;z-index:999;max-width:340px;box-shadow:0 4px 12px rgba(0,0,0,.35)';document.body.appendChild(el);}el.textContent=e.message||String(e);el.style.display='block';clearTimeout(el._t);el._t=setTimeout(()=>{el.style.display='none';},4500);};
async function load(){
  try{
    const d=await api('/api/dashboard');
    kMrr.textContent=`₹${(d.total_mrr_inr/100000).toFixed(1)}L / ₹${(d.arr_inr/100000).toFixed(0)}L`;
    kRisk.textContent=`₹${(d.at_risk_mrr_inr/100000).toFixed(1)}L`;
    kNrr.textContent=`${d.nrr_pct}% / ${d.grr_pct}%`;
    kHealth.textContent=`${d.avg_health}/100`;
    accRows.innerHTML=d.accounts.map(a=>`<tr><td><b>${esc(a.name)}</b></td><td>₹${Number(a.mrr_inr).toLocaleString('en-IN')}</td><td>-${a.usage_drop_pct}% use · ${a.support_tickets_30d} tkt · NPS ${a.nps}</td><td class="${esc(a.tier)}">${a.churn_prob_pct}% (${esc(a.tier)})</td><td>${a.health_score}</td><td>${esc(a.playbook)}</td><td><button data-del="${esc(a.id)}" style="padding:4px 8px;font-size:.75rem;border:1px solid #334155;border-radius:6px;background:#1E293B;color:#FDA4AF;cursor:pointer">Del</button></td></tr>`).join('');
    accRows.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{try{await api(`/api/accounts/${encodeURIComponent(b.dataset.del)}`,{method:'DELETE'});await load();}catch(e){showErr(e);}});
    cohortTbl.innerHTML=`<tr><th>Cohort</th><th>M0</th><th>M1</th><th>M2</th><th>M3</th><th>M4</th><th>M5</th></tr>`+d.cohorts.map(c=>`<tr><td><b>${esc(c.cohort)}</b></td>${[0,1,2,3,4,5].map(i=>c.m[i]!=null?`<td class="heat" style="background:rgba(56,189,248,${(c.m[i]-65)/35})">${c.m[i]}%</td>`:'<td>—</td>').join('')}</tr>`).join('');
  }catch(e){showErr(e);}
}
load();
