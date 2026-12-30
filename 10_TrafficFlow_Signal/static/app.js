const api=async(u,o)=>{const r=await fetch(u,o);return r.json();};
let state={ns_green_s:30,ew_green_s:25,cycle_s:63,phase:'NS',timer:0};
const cv=document.getElementById('simCanvas'), ctx=cv.getContext('2d');
let cars=[...Array(14)].map((_,i)=>({dir:i%2===0?'NS':'EW',pos:Math.random()*440,speed:1.6+Math.random()*1.1}));

function drawSim(){
  ctx.fillStyle='#0F172A'; ctx.fillRect(0,0,440,440);
  ctx.fillStyle='#1E293B'; ctx.fillRect(175,0,90,440); ctx.fillRect(0,175,440,90);
  ctx.strokeStyle='#475569'; ctx.setLineDash([8,8]); ctx.beginPath(); ctx.moveTo(220,0); ctx.lineTo(220,440); ctx.moveTo(0,220); ctx.lineTo(440,220); ctx.stroke(); ctx.setLineDash([]);
  // Signal lights
  const nsCol=state.phase==='NS'?'#10B981':'#EF4444', ewCol=state.phase==='EW'?'#10B981':'#EF4444';
  ctx.fillStyle=nsCol; ctx.beginPath(); ctx.arc(165,165,9,0,Math.PI*2); ctx.arc(275,275,9,0,Math.PI*2); ctx.fill();
  ctx.fillStyle=ewCol; ctx.beginPath(); ctx.arc(275,165,9,0,Math.PI*2); ctx.arc(165,275,9,0,Math.PI*2); ctx.fill();
  cars.forEach(c=>{
    const stopped=c.dir==='NS'?(state.phase!=='NS'&&c.pos>130&&c.pos<165):(state.phase!=='EW'&&c.pos>130&&c.pos<165);
    if(!stopped) c.pos=(c.pos+c.speed)%440;
    ctx.fillStyle=c.dir==='NS'?'#38BDF8':'#FACC15';
    if(c.dir==='NS') ctx.fillRect(195,c.pos,16,26); else ctx.fillRect(c.pos,230,26,16);
  });
  state.timer+=0.05;
  const dur=state.phase==='NS'?state.ns_green_s*0.2:state.ew_green_s*0.2;
  if(state.timer>dur){state.phase=state.phase==='NS'?'EW':'NS';state.timer=0;}
  ctx.fillStyle='#E2E8F0'; ctx.font='bold 12px system-ui'; ctx.fillText(`PHASE: ${state.phase} GREEN`,14,24);
  requestAnimationFrame(drawSim);
}

function getFlows(){return {N:+fN.value,S:+fS.value,E:+fE.value,W:+fW.value};}
async function optimize(){
  const d=await api('/api/optimize',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({flows:getFlows(),emergency_lane:emSel.value||null})});
  state.ns_green_s=d.ns_green_s; state.ew_green_s=d.ew_green_s; state.cycle_s=d.cycle_s;
  kCycle.textContent=`${d.cycle_s} s`; kSplit.textContent=`${d.ns_green_s}s / ${d.ew_green_s}s`;
  kDelay.textContent=`${d.avg_fixed_delay_s}s → ${d.avg_adaptive_delay_s}s`; kRed.textContent=`-${d.delay_reduction_pct}%`;
  laneRows.innerHTML=d.lane_stats.map(s=>`<tr><td><b>${s.lane}</b></td><td>${s.flow_vph}</td><td>${s.fixed_green_s}s</td><td><b>${s.adaptive_green_s}s</b></td><td>${s.fixed_delay_s}s</td><td>${s.adaptive_delay_s}s</td><td>${s.queue_veh} veh</td></tr>`).join('');
}
['N','S','E','W'].forEach(k=>document.getElementById('f'+k).oninput=(e)=>{document.getElementById('v'+k).textContent=e.target.value;});
optBtn.onclick=optimize; emSel.onchange=optimize;
saveBtn.onclick=()=>api('/api/snapshots',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario:'Live Tuning',flows:getFlows(),emergency_lane:emSel.value||null})});
optimize(); drawSim();
