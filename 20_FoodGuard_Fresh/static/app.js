const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
async function predict(){
  lt.textContent=`${tempIn.value}°C`; lh.textContent=`${hrsIn.value} h`; lm.textContent=`${humIn.value}%`;
  const d=await api('/api/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({item:itemSel.value,temp_c:+tempIn.value,hours:+hrsIn.value,humidity:+humIn.value})});
  spoilOut.innerHTML=`Status: <b>${esc(d.status)}</b> · Freshness: <b>${d.freshness_pct}%</b><br>Remaining: <b>${d.remaining_hours} h (${d.remaining_days} d)</b> · Q₁₀ Decay Rate: <b>${d.acceleration_factor}×</b>`;
}
async function loadBatches(){
  const d=await api('/api/batches');
  batchRows.innerHTML=d.batches.map(b=>`<tr><td><b>${esc(b.batch_name)}</b></td><td>${esc(b.item)}</td><td>${b.temp_c}°C / ${b.humidity_pct}%</td><td>${b.hours_elapsed}h</td><td><b>${b.freshness_pct}%</b></td><td>${b.remaining_hours}h</td><td><span class="q ${esc(b.status)}">${esc(b.status)}</span></td><td><button class="btn del" data-del="${b.id}">Del</button></td></tr>`).join('');
  document.querySelectorAll('[data-del]').forEach(x=>x.onclick=async()=>{await api(`/api/batches/${x.dataset.del}`,{method:'DELETE'});loadBatches();});
}
prCold.onclick=()=>{bnIn.value='Chilled Crate OK';tempIn.value=4;hrsIn.value=20;humIn.value=72;predict();};
prHot.onclick=()=>{bnIn.value='Truck Reefer Failure';tempIn.value=18;hrsIn.value=40;humIn.value=85;predict();};
saveBtn.onclick=async()=>{await api('/api/batches',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({batch_name:bnIn.value,item:itemSel.value,temp_c:+tempIn.value,hours:+hrsIn.value,humidity:+humIn.value})});loadBatches();};
(async()=>{
  const it=await api('/api/items');
  itemSel.innerHTML=it.items.map(x=>`<option>${esc(x)}</option>`).join('');
  ['itemSel','tempIn','hrsIn','humIn'].forEach(id=>document.getElementById(id).oninput=predict);
  const m=await api('/api/menu');
  const mxS=600, mxM=300;
  matrixChart.innerHTML=`<svg viewBox="0 0 440 240" width="100%"><rect width="440" height="240" fill="#FAF5EE" rx="8"/><line x1="${m.avg_sold/mxS*440}" y1="0" x2="${m.avg_sold/mxS*440}" y2="240" stroke="#CBD5E1" stroke-dasharray="4 3"/><line x1="0" y1="${240-m.avg_margin_inr/mxM*240}" x2="440" y2="${240-m.avg_margin_inr/mxM*240}" stroke="#CBD5E1" stroke-dasharray="4 3"/>`+m.dishes.map(d=>{const cx=(d.sold/mxS)*400+20,cy=220-(d.margin_inr/mxM)*190,col=d.quadrant==='STAR'?'#15803D':d.quadrant==='PUZZLE'?'#1D4ED8':d.quadrant==='PLOWHORSE'?'#D97706':'#DC2626';return `<circle cx="${cx}" cy="${cy}" r="8" fill="${col}"/><text x="${cx+10}" y="${cy+4}" font-size="9" fill="#291D14">${esc(d.name.slice(0,14))}</text>`;}).join('')+`</svg>`;
  dishRows.innerHTML=m.dishes.map(d=>`<tr><td><b>${esc(d.name)}</b></td><td>₹${d.cost_inr}</td><td>₹${d.price_inr}</td><td>${d.food_cost_pct}%</td><td><b>₹${d.margin_inr}</b></td><td>${d.sold}</td><td><span class="q ${d.quadrant}">${d.quadrant}</span></td></tr>`).join('');
  predict(); loadBatches();
})();
