const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
async function run(){
  const d=await api('/api/evaluate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt:pIn.value,context:cIn.value,response:rIn.value,expected:eIn.value})});
  metrics.innerHTML=`<div class="kpi"><span>Composite Rubric</span><strong>${d.rubric_score}/100</strong></div><div class="kpi"><span>ROUGE-1 F1</span><strong>${d.rouge1_f1_pct}%</strong></div><div class="kpi"><span>Groundedness</span><strong>${d.groundedness_pct}%</strong></div><div class="kpi"><span>Hallucination Risk</span><strong>${d.hallucination_risk_pct}%</strong></div><div class="kpi"><span>Input Tokens</span><strong>${d.input_tokens}</strong></div><div class="kpi"><span>Output Tokens</span><strong>${d.output_tokens}</strong></div>`;
  costRows.innerHTML=d.costs.map(c=>`<tr><td>${esc(c.model)}</td><td><b>$${c.per_1k_calls_usd.toFixed(4)}</b></td></tr>`).join('');
}
async function loadEvals(){
  const d=await api('/api/evaluations');
  evalRows.innerHTML=d.evaluations.map(e=>`<tr><td><b>${esc(e.name)}</b></td><td><b>${e.rubric_score}</b>/100</td><td>${e.rouge1_f1_pct}%</td><td>${e.groundedness_pct}%</td><td>${e.hallucination_risk_pct}%</td><td>${e.input_tokens}/${e.output_tokens}</td><td><button class="btn del" data-del="${e.id}">Del</button></td></tr>`).join('');
  document.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{await api(`/api/evaluations/${b.dataset.del}`,{method:'DELETE'});loadEvals();});
}
prGood.onclick=()=>{nmIn.value='Grounded Solar RAG';rIn.value='The Chennai solar microgrid reached 22.4% IRR and cut peak evening draw by 38% in 2026.';run();};
prBad.onclick=()=>{nmIn.value='Hallucination Stress Test';rIn.value='The rocket colony on Mars produced quantum fusion electricity at 99% profit.';run();};
evalBtn.onclick=run;
saveBtn.onclick=async()=>{await api('/api/evaluations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:nmIn.value,prompt:pIn.value,context:cIn.value,response:rIn.value,expected:eIn.value})});run();loadEvals();};
run(); loadEvals();
