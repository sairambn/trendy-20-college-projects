const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function predict(){
  lt.textContent=`${tempIn.value}°C`; lh.textContent=`${hrsIn.value} h`; lm.textContent=`${humIn.value}%`;
  const d=await (await fetch('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({item:itemSel.value,temp_c:+tempIn.value,hours:+hrsIn.value,humidity:+humIn.value})})).json();
  spoilOut.innerHTML=`Status: <b>${esc(d.status)}</b> · Freshness: <b>${d.freshness_pct}%</b><br>Remaining: <b>${d.remaining_hours} h (${d.remaining_days} d)</b> · Q₁₀ Decay Rate: <b>${d.acceleration_factor}×</b>`;
}
(async()=>{
  const it=await (await fetch('/api/items')).json();
  itemSel.innerHTML=it.items.map(x=>`<option>${esc(x)}</option>`).join('');
  ['itemSel','tempIn','hrsIn','humIn'].forEach(id=>document.getElementById(id).oninput=predict);
  const m=await (await fetch('/api/menu')).json();
  const mxS=600, mxM=300;
  matrixChart.innerHTML=`<svg viewBox="0 0 440 240" width="100%"><rect width="440" height="240" fill="#FAF5EE" rx="8"/><line x1="${m.avg_sold/mxS*440}" y1="0" x2="${m.avg_sold/mxS*440}" y2="240" stroke="#CBD5E1" stroke-dasharray="4 3"/><line x1="0" y1="${240-m.avg_margin_inr/mxM*240}" x2="440" y2="${240-m.avg_margin_inr/mxM*240}" stroke="#CBD5E1" stroke-dasharray="4 3"/>`+m.dishes.map(d=>{const cx=(d.sold/mxS)*400+20,cy=220-(d.margin_inr/mxM)*190,col=d.quadrant==='STAR'?'#15803D':d.quadrant==='PUZZLE'?'#1D4ED8':d.quadrant==='PLOWHORSE'?'#D97706':'#DC2626';return `<circle cx="${cx}" cy="${cy}" r="8" fill="${col}"/><text x="${cx+10}" y="${cy+4}" font-size="9" fill="#291D14">${esc(d.name.slice(0,14))}</text>`;}).join('')+`</svg>`;
  dishRows.innerHTML=m.dishes.map(d=>`<tr><td><b>${esc(d.name)}</b></td><td>₹${d.cost_inr}</td><td>₹${d.price_inr}</td><td>${d.food_cost_pct}%</td><td><b>₹${d.margin_inr}</b></td><td>${d.sold}</td><td><span class="q ${d.quadrant}">${d.quadrant}</span></td></tr>`).join('');
  predict();
})();
