const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function run(){
  const d=await (await fetch('/api/evaluate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt:pIn.value,context:cIn.value,response:rIn.value,expected:eIn.value})})).json();
  metrics.innerHTML=`<div class="kpi"><span>Composite Rubric</span><strong>${d.rubric_score}/100</strong></div><div class="kpi"><span>ROUGE-1 F1</span><strong>${d.rouge1_f1_pct}%</strong></div><div class="kpi"><span>Groundedness</span><strong>${d.groundedness_pct}%</strong></div><div class="kpi"><span>Hallucination Risk</span><strong>${d.hallucination_risk_pct}%</strong></div><div class="kpi"><span>Input Tokens</span><strong>${d.input_tokens}</strong></div><div class="kpi"><span>Output Tokens</span><strong>${d.output_tokens}</strong></div>`;
  costRows.innerHTML=d.costs.map(c=>`<tr><td>${esc(c.model)}</td><td><b>$${c.per_1k_calls_usd.toFixed(4)}</b></td></tr>`).join('');
}
evalBtn.onclick=run; run();
