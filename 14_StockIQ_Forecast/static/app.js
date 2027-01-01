const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const api=async(u,o)=>{const r=await fetch(u,o);let d={};try{d=await r.json();}catch{}if(!r.ok)throw new Error(d.error||`HTTP ${r.status}`);return d;};
const showErr=(e)=>{let el=document.getElementById('errBanner');if(!el){el=document.createElement('div');el.id='errBanner';el.style.cssText='position:fixed;bottom:16px;right:16px;background:#991B1B;color:#fff;padding:10px 14px;border-radius:8px;font-size:.85rem;z-index:999;max-width:340px;box-shadow:0 4px 12px rgba(0,0,0,.25)';document.body.appendChild(el);}el.textContent=e.message||String(e);el.style.display='block';clearTimeout(el._t);el._t=setTimeout(()=>{el.style.display='none';},4500);};
async function loadSkus(){
  try{
    const d=await api('/api/skus'); kAlerts.textContent=d.reorder_alerts;
    skuRows.innerHTML=d.skus.map(s=>`<tr><td><b>${esc(s.code)}</b><br><small>${esc(s.name)}</small></td><td><b>${esc(s.matrix_class)}</b></td><td>₹${Number(s.annual_value_inr).toLocaleString('en-IN')}</td><td>${s.on_hand}</td><td>${s.eoq}</td><td>${s.safety_stock}</td><td><b>${s.reorder_point}</b></td><td>${s.days_of_cover}d</td><td><span class="st ${esc(s.status)}">${esc(s.status)}</span></td><td><button class="btn" data-del="${esc(s.code)}" style="padding:4px 8px;font-size:.75rem;background:#FEE2E2;color:#991B1B">Del</button></td></tr>`).join('');
    skuRows.querySelectorAll('[data-del]').forEach(b=>b.onclick=async()=>{try{await api(`/api/skus/${encodeURIComponent(b.dataset.del)}`,{method:'DELETE'});await loadSkus();}catch(e){showErr(e);}});
  }catch(e){showErr(e);}
}
async function runFc(){
  try{
    const h=histIn.value.split(',').map(s=>s.trim()).filter(Boolean).map(Number).filter(x=>!isNaN(x));
    if(!h.length){fcChart.innerHTML='';fcStat.textContent='Enter comma-separated numeric history values.';return;}
    const d=await api('/api/forecast',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({history:h,alpha:+alphaIn.value})});
    const all=[...h,...d.forecast], mx=Math.max(1,...all), w=680, ht=160, p=26;
    const x=i=>p+(i/Math.max(all.length-1,1))*(w-p*2), y=v=>ht-p-(v/mx)*(ht-p*2);
    fcChart.innerHTML=`<svg viewBox="0 0 ${w} ${ht}" width="100%"><polyline fill="none" stroke="#0F4C81" stroke-width="2.5" points="${h.map((v,i)=>`${x(i)},${y(v)}`).join(' ')}"/><polyline fill="none" stroke="#EA580C" stroke-width="2.5" stroke-dasharray="6 4" points="${all.slice(h.length-1).map((v,i)=>`${x(h.length-1+i)},${y(v)}`).join(' ')}"/></svg>`;
    fcStat.textContent=`Next 4-period forecast: ${d.forecast.join(', ')} · Backtest MAPE: ${d.mape_pct}%`;
  }catch(e){showErr(e);}
}
fcBtn.onclick=runFc; loadSkus(); runFc();
