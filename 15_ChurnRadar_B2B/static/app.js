const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
(async()=>{
  const d=await (await fetch('/api/dashboard')).json();
  kMrr.textContent=`₹${(d.total_mrr_inr/100000).toFixed(1)}L / ₹${(d.arr_inr/100000).toFixed(0)}L`;
  kRisk.textContent=`₹${(d.at_risk_mrr_inr/100000).toFixed(1)}L`;
  kNrr.textContent=`${d.nrr_pct}% / ${d.grr_pct}%`;
  kHealth.textContent=`${d.avg_health}/100`;
  accRows.innerHTML=d.accounts.map(a=>`<tr><td><b>${esc(a.name)}</b></td><td>₹${Number(a.mrr_inr).toLocaleString('en-IN')}</td><td>-${a.usage_drop_pct}% use · ${a.support_tickets_30d} tkt · NPS ${a.nps}</td><td class="${esc(a.tier)}">${a.churn_prob_pct}% (${esc(a.tier)})</td><td>${a.health_score}</td><td>${esc(a.playbook)}</td></tr>`).join('');
  cohortTbl.innerHTML=`<tr><th>Cohort</th><th>M0</th><th>M1</th><th>M2</th><th>M3</th><th>M4</th><th>M5</th></tr>`+d.cohorts.map(c=>`<tr><td><b>${esc(c.cohort)}</b></td>${[0,1,2,3,4,5].map(i=>c.m[i]!=null?`<td class="heat" style="background:rgba(56,189,248,${(c.m[i]-65)/35})">${c.m[i]}%</td>`:'<td>—</td>').join('')}</tr>`).join('');
})();
