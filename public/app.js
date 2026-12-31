const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const REPO='https://github.com/sairambn/trendy-20-college-projects/tree/main/';
let ALL=[], activeCat='All', SHORTLIST=new Set(JSON.parse(localStorage.getItem('pc_shortlist')||'[]')), toastTimer;
function showToast(msg){toast.textContent=msg;toast.classList.remove('hidden');clearTimeout(toastTimer);toastTimer=setTimeout(()=>toast.classList.add('hidden'),2400);}
async function copyText(txt,msg){try{await navigator.clipboard.writeText(txt);showToast(msg||'Copied!');}catch{showToast('Select & copy manually');}}
function csvSafe(v){const s=String(v??'');return /^[=+\-@\t\r]/.test(s)?"'"+s:s;}

function drawCategoryChart(){
  const map={};
  ALL.forEach(p=>{if(!map[p.cat])map[p.cat]={count:0,maxVal:0};map[p.cat].count++;map[p.cat].maxVal+=p.price_max;});
  const rows=Object.entries(map).sort((a,b)=>b[1].maxVal-a[1].maxVal);
  const mx=Math.max(1,...rows.map(r=>r[1].maxVal));
  catChart.innerHTML=`<div style="font-size:.8rem;color:#94A3B8;margin-bottom:8px;font-weight:600">PORTFOLIO VALUE BY CATEGORY (MAX SINGLE-SALE INR)</div>`+
    `<svg viewBox="0 0 760 ${rows.length*28+8}" width="100%">`+
    rows.map(([cat,v],i)=>{
      const bw=Math.max(10,(v.maxVal/mx)*420);
      return `<text x="2" y="${19+i*28}" font-size="12" fill="#E2E8F0">${esc(cat)} (${v.count})</text>`+
             `<rect x="175" y="${6+i*28}" width="${bw}" height="17" rx="5" fill="#6366F1"/>`+
             `<text x="${184+bw}" y="${19+i*28}" font-size="12" font-weight="700" fill="#34D399">₹${v.maxVal.toLocaleString('en-IN')}</text>`;
    }).join('')+`</svg>`;
}

function updateShortlistBar(){
  localStorage.setItem('pc_shortlist',JSON.stringify([...SHORTLIST]));
  if(SHORTLIST.size===0){shortlistBar.classList.add('hidden');return;}
  const picked=ALL.filter(p=>SHORTLIST.has(p.id));
  const lo=picked.reduce((a,b)=>a+b.price_min,0), hi=picked.reduce((a,b)=>a+b.price_max,0);
  shortlistInfo.innerHTML=`<strong>${picked.length}</strong> shortlisted · Est. <b>₹${lo.toLocaleString('en-IN')}–₹${hi.toLocaleString('en-IN')}</b>`;
  shortlistBar.classList.remove('hidden');
}

const LAB_MAP={'01':'triage','02':'phish','03':'agri','04':'fraud','05':'resume','06':'chain','07':'solar','08':'carbon','09':'route','10':'traffic','11':'med','12':'legal','13':'sm2','14':'stock','15':'churn','16':'cvss','17':'disaster','18':'prompt','19':'fair','20':'q10'};
function activateLab(kind){
  document.querySelectorAll('.ltab').forEach(x=>x.classList.toggle('active',x.dataset.lab===kind));
  renderLab(kind);
}
function updateRev(){
  const p=+rngPrice.value, v=+rngVol.value, up=+rngUp.value/100;
  lblPrice.textContent=`₹${p.toLocaleString('en-IN')}`;
  lblVol.textContent=v; lblUp.textContent=`${Math.round(up*100)}%`;
  const mo=Math.round(v*(p+up*3000));
  revMo.textContent=`₹${mo.toLocaleString('en-IN')}`;
  revYr.textContent=`₹${(mo*12).toLocaleString('en-IN')}`;
}
['rngPrice','rngVol','rngUp'].forEach(id=>document.getElementById(id).oninput=updateRev);

function renderGrid(){
  const q=searchIn.value.trim().toLowerCase();
  const list=ALL.filter(p=>{
    const catOk=activeCat==='All'||p.cat===activeCat;
    const qOk=!q||`${p.title} ${p.subtitle} ${p.algo} ${p.depts} ${p.tags.join(' ')}`.toLowerCase().includes(q);
    return catOk&&qOk;
  });
  resultCount.textContent=`(${list.length} of ${ALL.length} shown)`;
  grid.innerHTML=list.length?list.map(p=>{
    const saved=SHORTLIST.has(p.id);
    return `
    <article class="pcard ${saved?'saved':''}">
      <div class="p-top"><span class="num">#${p.id} · ${esc(p.cat)}</span><span class="price">₹${(p.price_min/1000).toFixed(0)}k–₹${(p.price_max/1000).toFixed(0)}k</span></div>
      <h3>${esc(p.title)}</h3>
      <p class="sub">${esc(p.subtitle)}</p>
      <div class="algo"><b>Core Engine:</b> ${esc(p.algo)}</div>
      <div class="meta-row"><span>${esc(p.depts)}</span><span class="pass">✓ 10/10 QA</span></div>
      <div class="p-actions">
        <button class="btn secondary sm" data-try="${p.id}">Try Live</button>
        <button class="btn primary sm" data-open="${p.id}">Viva &amp; Run</button>
        <button class="btn ghost sm ${saved?'saved':''}" data-save="${p.id}">${saved?'✓ Saved':'+ Save'}</button>
        <a class="btn ghost sm" href="${REPO}${esc(p.folder)}" target="_blank" rel="noopener">GitHub ↗</a>
      </div>
    </article>`;}).join(''):`<div class="empty">No projects match "<b>${esc(q)}</b>". Clear search to view all 20.</div>`;
  document.querySelectorAll('[data-try]').forEach(b=>b.onclick=()=>{
    const kind=LAB_MAP[b.dataset.try];
    if(kind){activateLab(kind);document.getElementById('lab').scrollIntoView({behavior:'smooth'});}
  });
  document.querySelectorAll('[data-save]').forEach(b=>b.onclick=()=>{
    const id=b.dataset.save;
    if(SHORTLIST.has(id))SHORTLIST.delete(id); else SHORTLIST.add(id);
    updateShortlistBar(); renderGrid();
  });
  document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>{
    const p=ALL.find(x=>x.id===b.dataset.open);
    const cmd=`git clone https://github.com/sairambn/trendy-20-college-projects.git\ncd trendy-20-college-projects/${p.folder}\npython -m app.server --port ${p.port}`;
    mContent.innerHTML=`
      <span class="num">#${p.id} · ${esc(p.cat)} · Port ${p.port}</span>
      <h2 style="margin:10px 0 4px">${esc(p.title)}</h2>
      <p class="muted">${esc(p.subtitle)}</p>
      <p><b>Target Departments:</b> ${esc(p.depts)}<br><b>Recommended Sale Price:</b> ₹${p.price_min.toLocaleString('en-IN')} – ₹${p.price_max.toLocaleString('en-IN')}</p>
      <p><b>Core Algorithm:</b> ${esc(p.algo)}</p>
      <p><b>30-Second Viva Wow Moment:</b> ${esc(p.wow)}</p>
      <div style="display:flex;justify-content:space-between;align-items:center"><b>Run Full SQLite App Locally:</b><button id="copyCmdBtn" class="btn ghost sm">Copy Command</button></div>
      <pre>${esc(cmd)}</pre>
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        <a class="btn primary sm" href="${REPO}${esc(p.folder)}/PROJECT_REPORT.md" target="_blank" rel="noopener">PROJECT_REPORT.md ↗</a>
        <a class="btn secondary sm" href="${REPO}${esc(p.folder)}/MONETIZATION.md" target="_blank" rel="noopener">MONETIZATION.md ↗</a>
        <a class="btn ghost sm" href="${REPO}${esc(p.folder)}" target="_blank" rel="noopener">Folder on GitHub ↗</a>
      </div>`;
    document.getElementById('copyCmdBtn').onclick=()=>copyText(cmd,'Launch command copied!');
    modal.classList.remove('hidden');
  });
}

function renderLab(kind){
  if(kind==='triage'){
    labBody.innerHTML=`<div class="lab-grid"><label>Heart Rate (bpm)<input id="tHr" type="number" value="118"/></label><label>SpO₂ (%)<input id="tSp" type="number" value="91"/></label><label>Systolic BP (mmHg)<input id="tBp" type="number" value="88"/></label><label>Resp Rate (/min)<input id="tRr" type="number" value="25"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{
      const hr=+tHr.value, sp=+tSp.value, bp=+tBp.value, rr=+tRr.value; let s=0, f=[];
      if(rr<=8||rr>=25){s+=3;f.push(`RR ${rr} (+3)`);}else if(rr>=21){s+=2;f.push(`RR ${rr} (+2)`);}
      if(sp<=91){s+=3;f.push(`SpO₂ ${sp}% (+3)`);}else if(sp<=93){s+=2;f.push(`SpO₂ ${sp}% (+2)`);}else if(sp<=95){s+=1;f.push(`SpO₂ ${sp}% (+1)`);}
      if(bp<=90||bp>=220){s+=3;f.push(`SBP ${bp} (+3)`);}else if(bp<=100){s+=2;f.push(`SBP ${bp} (+2)`);}
      if(hr<=40||hr>=131){s+=3;f.push(`HR ${hr} (+3)`);}else if(hr>=111){s+=2;f.push(`HR ${hr} (+2)`);}else if(hr>=91||hr<=50){s+=1;f.push(`HR ${hr} (+1)`);}
      const esi=s>=7?'ESI-1 RESUSCITATION':s>=5?'ESI-2 EMERGENT':s>=3?'ESI-3 URGENT':'ESI-4/5 STABLE';
      lRes.innerHTML=`<b>NEWS2 Score: ${s} → ${esi}</b><br>Drivers: ${f.join(' · ')||'All vitals normal.'}`;
    };
    ['tHr','tSp','tBp','tRr'].forEach(id=>document.getElementById(id).oninput=go); go();
  } else if(kind==='agri'){
    labBody.innerHTML=`<div class="lab-grid"><label>Nitrogen (N)<input id="aN" type="number" value="90"/></label><label>Phosphorus (P)<input id="aP" type="number" value="42"/></label><label>Potassium (K)<input id="aK" type="number" value="45"/></label><label>Rainfall (mm)<input id="aR" type="number" value="210"/></label></div><div id="lRes" class="lab-res"></div>`;
    const prof=[['Rice',90,42,42,220],['Wheat',85,40,35,75],['Maize',78,48,22,85],['Cotton',118,46,20,80],['Chickpea',40,68,80,80],['Coffee',101,29,30,158]];
    const go=()=>{
      const v=[+aN.value,+aP.value,+aK.value,+aR.value];
      const ranked=prof.map(p=>({name:p[0],d:Math.hypot((v[0]-p[1])/30,(v[1]-p[2])/20,(v[2]-p[3])/25,(v[3]-p[4])/60)})).sort((a,b)=>a.d-b.d).slice(0,3);
      lRes.innerHTML=`<b>Top Recommended Crops:</b> ` + ranked.map((r,i)=>`#${i+1} <b>${r.name}</b> (${Math.max(15,Math.round(98-r.d*22))}% fit)`).join(' · ');
    };
    ['aN','aP','aK','aR'].forEach(id=>document.getElementById(id).oninput=go); go();
  } else if(kind==='resume'){
    labBody.innerHTML=`<div class="lab-grid"><label>Job Description Skills<input id="rJd" value="python, sql, docker, kubernetes, react, aws"/></label><label>Resume Skills<input id="rCv" value="python, sql, react, git, flask"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{
      const jd=new Set(rJd.value.toLowerCase().split(',').map(s=>s.trim()).filter(Boolean));
      const cv=new Set(rCv.value.toLowerCase().split(',').map(s=>s.trim()).filter(Boolean));
      const matched=[...jd].filter(x=>cv.has(x)), missing=[...jd].filter(x=>!cv.has(x));
      const pct=Math.round((matched.length/Math.max(jd.size,1))*100);
      lRes.innerHTML=`<b>Skill Match: ${pct}%</b> · Matched: ${matched.map(esc).join(', ')||'none'}<br>Missing Gaps: <span style="color:#FDA4AF">${missing.map(esc).join(', ')||'none!'}</span>`;
    };
    rJd.oninput=go; rCv.oninput=go; go();
  } else if(kind==='chain'){
    labBody.innerHTML=`<label>Certificate Payload (edit 1 char to watch SHA-256 avalanche!)</label><input id="chIn" value="CERT-2026-1001 | Aarav K | B.Tech CSE | CGPA 9.18"/><div id="lRes" class="lab-res"></div>`;
    const go=async()=>{
      const buf=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(chIn.value));
      const hex=[...new Uint8Array(buf)].map(b=>b.toString(16).padStart(2,'0')).join('');
      lRes.innerHTML=`<b>Live SHA-256 Leaf Digest:</b><br><code style="word-break:break-all">${hex}</code>`;
    };
    chIn.oninput=go; go();
  } else if(kind==='solar'){
    labBody.innerHTML=`<div class="lab-grid"><label>Monthly Bill (kWh)<input id="sKwh" type="number" value="1200"/></label><label>Tariff (₹/kWh)<input id="sTar" type="number" step="0.5" value="8.5"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{
      const kw=Math.max(1,Math.round((+sKwh.value/30)/(5.4*0.78)*10)/10), capex=kw*55000*0.8, yrSav=kw*5.4*0.78*365*+sTar.value, pb=(capex/Math.max(yrSav,1)).toFixed(1);
      lRes.innerHTML=`Recommended Array: <b>${kw} kW</b> · Net CAPEX (after 20% subsidy): <b>₹${Math.round(capex).toLocaleString('en-IN')}</b> · Yr-1 Savings: <b>₹${Math.round(yrSav).toLocaleString('en-IN')}</b> · Payback: <b>${pb} yrs</b>`;
    };
    sKwh.oninput=go; sTar.oninput=go; go();
  } else if(kind==='phish'){
    labBody.innerHTML=`<label>Test URL (try Cyrillic homograph, @ redirect, .xyz, IP address)</label><input id="urlIn" value="http://paypa1-secure.xyz/login@verify-account"/><div id="lRes" class="lab-res"></div>`;
    const go=()=>{
      const u=urlIn.value.trim(); let score=0, notes=[];
      if(/[^\x00-\x7F]/.test(u)){score+=38;notes.push('Unicode Homograph / non-ASCII chars (+38)');}
      if(u.includes('@')){score+=22;notes.push('@ credential redirect (+22)');}
      if(/\.xyz|\.tk|\.top|\.zip|\.click/i.test(u)){score+=20;notes.push('High-risk TLD (+20)');}
      if(/paypa1|g00gle|amaz0n|micr0soft|sbi-|hdfc-/i.test(u)){score+=28;notes.push('Brand typosquatting (+28)');}
      if(/^http:\/\//i.test(u)){score+=10;notes.push('Unencrypted HTTP (+10)');}
      if(/\d{1,3}(\.\d{1,3}){3}/.test(u)){score+=25;notes.push('Raw IP host (+25)');}
      score=Math.min(100,score); const v=score>=65?'PHISHING':score>=35?'SUSPICIOUS':'SAFE';
      lRes.innerHTML=`<b>Risk Score: ${score}/100 (${v})</b><br>${notes.map(esc).join(' · ')||'No obvious red flags.'}`;
    };
    urlIn.oninput=go; go();
  } else if(kind==='fraud'){
    labBody.innerHTML=`<div class="lab-grid"><label>Route Preset<select id="rtSel"><option value="19.07,72.87,51.50,-0.12">Mumbai → London (~7,190 km)</option><option value="13.08,80.27,12.97,77.59">Chennai → Bengaluru (~290 km)</option><option value="28.61,77.21,40.71,-74.00">Delhi → New York (~11,760 km)</option></select></label><label>Minutes Between Swipes<input id="minIn" type="number" min="1" value="20"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{
      const [a1,o1,a2,o2]=rtSel.value.split(',').map(Number), r=Math.PI/180;
      const dLat=(a2-a1)*r, dLon=(o2-o1)*r;
      const h=Math.sin(dLat/2)**2+Math.cos(a1*r)*Math.cos(a2*r)*Math.sin(dLon/2)**2;
      const km=2*6371*Math.asin(Math.sqrt(h));
      const kmh=km/Math.max(+minIn.value/60,0.01);
      lRes.innerHTML=`Distance: <b>${Math.round(km).toLocaleString()} km</b> · Implied Speed: <b>${Math.round(kmh).toLocaleString()} km/h</b> → <b>${kmh>900?'BLOCK (IMPOSSIBLE TRAVEL)':'PLAUSIBLE TRAVEL'}</b>`;
    };
    rtSel.onchange=go; minIn.oninput=go; go();
  } else if(kind==='cvss'){
    labBody.innerHTML=`<div class="lab-grid"><label>Attack Vector<select id="cAv"><option value="0.85">Network (0.85)</option><option value="0.62">Adjacent (0.62)</option><option value="0.55">Local (0.55)</option></select></label><label>C/I/A Impact<select id="cImp"><option value="0.56">High (0.56)</option><option value="0.22">Low (0.22)</option></select></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const av=+cAv.value, imp=+cImp.value, iss=1-(1-imp)**3, I=6.42*iss, E=8.22*av*0.77*0.85*0.85, b=Math.ceil(Math.min(10,I+E)*10)/10; lRes.innerHTML=`CVSS v3.1 Base Score: <b>${b}</b> (${b>=9?'CRITICAL':b>=7?'HIGH':'MEDIUM'}) · Impact ${I.toFixed(2)} · Exploitability ${E.toFixed(2)}`;};
    cAv.onchange=go; cImp.onchange=go; go();
  } else if(kind==='fair'){
    labBody.innerHTML=`<div class="lab-grid"><label>Group A Selection Rate (%)<input id="rA" type="number" value="42"/></label><label>Group B Selection Rate (%)<input id="rB" type="number" value="28"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const hi=Math.max(+rA.value,+rB.value,1), lo=Math.min(+rA.value,+rB.value), ratio=lo/hi; lRes.innerHTML=`EEOC 4/5ths Disparate-Impact Ratio: <b>${ratio.toFixed(2)}</b> → <b>${ratio>=0.8?'FAIR (PASSES 4/5ths)':'BIAS ALERT (< 0.80)'}</b>`;};
    rA.oninput=go; rB.oninput=go; go();
  } else if(kind==='carbon'){
    labBody.innerHTML=`<div class="lab-grid"><label>Monthly Electricity (kWh)<input id="cbElec" type="number" value="4200"/></label><label>Diesel Fuel (L/month)<input id="cbDies" type="number" value="280"/></label><label>Business Flights (km/yr)<input id="cbFlt" type="number" value="18000"/></label><label>Solar Switch (%)<input id="cbSol" type="number" min="0" max="100" value="60"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{
      const s2=(+cbElec.value*12*0.82)/1000, s1=(+cbDies.value*12*2.68)/1000, s3=(+cbFlt.value*0.21)/1000;
      const tot=s1+s2+s3, abated=s2*(+cbSol.value/100);
      lRes.innerHTML=`<b>Total Footprint: ${tot.toFixed(2)} tCO₂e/yr</b> (S1 ${s1.toFixed(1)} · S2 ${s2.toFixed(1)} · S3 ${s3.toFixed(1)})<br>After ${+cbSol.value}% Solar PPA: <b>${(tot-abated).toFixed(2)} tCO₂e/yr</b> (-${abated.toFixed(2)} t saved, ≈${Math.round(abated*46)} trees)`;
    };
    ['cbElec','cbDies','cbFlt','cbSol'].forEach(id=>document.getElementById(id).oninput=go); go();
  } else if(kind==='route'){
    labBody.innerHTML=`<div class="lab-grid"><label>Naive Route Distance (km)<input id="rtN" type="number" value="78"/></label><label>2-opt Optimized (km)<input id="rtO" type="number" value="54"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const saved=Math.max(0,+rtN.value-+rtO.value), pct=(saved/Math.max(+rtN.value,1)*100).toFixed(1), fuel=saved/6.5, co2=fuel*2.68; lRes.innerHTML=`Saved: <b>${saved.toFixed(1)} km (${pct}%)</b> · Fuel: <b>${fuel.toFixed(1)} L (₹${Math.round(fuel*94)})</b> · CO₂ Cut: <b>${co2.toFixed(1)} kg/trip</b>`;};
    rtN.oninput=go; rtO.oninput=go; go();
  } else if(kind==='traffic'){
    labBody.innerHTML=`<div class="lab-grid"><label>NS Critical Flow (vph)<input id="tfNs" type="number" value="820"/></label><label>EW Critical Flow (vph)<input id="tfEw" type="number" value="340"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const yns=+tfNs.value/1800, yew=+tfEw.value/1800, Y=Math.min(0.88,yns+yew), C=Math.max(40,Math.min(140,(1.5*8+5)/(1-Y))), gns=(C-8)*(yns/Math.max(yns+yew,0.01)), gew=(C-8)-gns; lRes.innerHTML=`Webster Optimal Cycle: <b>${C.toFixed(1)} s</b> · NS Green: <b>${gns.toFixed(1)} s</b> · EW Green: <b>${gew.toFixed(1)} s</b> (Saturation Y=${Y.toFixed(2)})`;};
    tfNs.oninput=go; tfEw.oninput=go; go();
  } else if(kind==='med'){
    labBody.innerHTML=`<div class="lab-grid"><label>Drug Pair Preset<select id="mdSel"><option value="warfarin+aspirin">Warfarin + Aspirin (MAJOR)</option><option value="simvastatin+clarithromycin">Simvastatin + Clarithromycin (CONTRAINDICATED)</option><option value="clopidogrel+omeprazole">Clopidogrel + Omeprazole (MAJOR)</option><option value="paracetamol+pantoprazole">Paracetamol + Pantoprazole (SAFE)</option></select></label><label>Patient eGFR (mL/min)<input id="mdGfr" type="number" value="60"/></label></div><div id="lRes" class="lab-res"></div>`;
    const info={'warfarin+aspirin':['HIGH_RISK (72/100)','Severe GI & systemic bleeding risk.'],'simvastatin+clarithromycin':['UNSAFE (55/100)','Rhabdomyolysis via CYP3A4 blockade.'],'clopidogrel+omeprazole':['HIGH_RISK (72/100)','CYP2C19 blocks activation; switch to pantoprazole.'],'paracetamol+pantoprazole':['SAFE (100/100)','No hazardous interaction detected.']};
    const go=()=>{const [st,msg]=info[mdSel.value]; const rn=+mdGfr.value<30?' · Renal Alert: avoid Metformin!':''; lRes.innerHTML=`Status: <b>${st}</b> — ${msg}${rn}`;};
    mdSel.onchange=go; mdGfr.oninput=go; go();
  } else if(kind==='legal'){
    labBody.innerHTML=`<label>Contract Snippet</label><input id="lgIn" value="Client agrees to unlimited liability, auto-renew terms, and shall not compete for 24 months."/><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const t=lgIn.value, f=[]; let sc=0; if(/unlimited liability/i.test(t)){sc+=28;f.push('Uncapped Liability (+28)');} if(/auto-?renew|automatically renew/i.test(t)){sc+=14;f.push('Auto-Renewal (+14)');} if(/non-compete|shall not compete/i.test(t)){sc+=20;f.push('Non-Compete (+20)');} if(/indemnif/i.test(t)){sc+=22;f.push('Broad Indemnity (+22)');} if(/confidential|nda/i.test(t)){sc=Math.max(0,sc-6);f.push('NDA Protection (-6)');} lRes.innerHTML=`Contract Risk: <b>${Math.min(100,sc)}/100</b> — ${f.join(' · ')||'Low risk baseline.'}`;};
    lgIn.oninput=go; go();
  } else if(kind==='sm2'){
    labBody.innerHTML=`<div class="lab-grid"><label>Previous Interval (days)<input id="smIv" type="number" value="6"/></label><label>Ease Factor (EF)<input id="smEf" type="number" step="0.1" value="2.5"/></label><label>Recall Quality (0–5)<select id="smQ"><option value="5">5 — Easy</option><option value="4" selected>4 — Good</option><option value="3">3 — Hard</option><option value="1">1 — Forgot</option></select></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const q=+smQ.value, ef=+smEf.value, iv=q<3?1:Math.max(1,Math.round(+smIv.value*ef)), nef=Math.max(1.3,+(ef+(0.1-(5-q)*(0.08+(5-q)*0.02))).toFixed(2)); lRes.innerHTML=`Next Review: <b>${iv} day(s)</b> · Updated Ease Factor: <b>${nef}</b> (${q<3?'Reset to Day 1':'Mastery Reinforced'})`;};
    ['smIv','smEf','smQ'].forEach(id=>document.getElementById(id).oninput=go); go();
  } else if(kind==='stock'){
    labBody.innerHTML=`<div class="lab-grid"><label>Annual Demand (units)<input id="stD" type="number" value="4200"/></label><label>Order Cost (₹)<input id="stS" type="number" value="1200"/></label><label>Holding Cost (₹/unit/yr)<input id="stH" type="number" value="180"/></label><label>Lead Time (days)<input id="stL" type="number" value="10"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const eoq=Math.sqrt(2*+stD.value*+stS.value/Math.max(+stH.value,1)), dd=+stD.value/365, ss=1.65*(dd*0.2)*Math.sqrt(+stL.value), rop=dd*+stL.value+ss; lRes.innerHTML=`EOQ: <b>${eoq.toFixed(1)} units</b> · 95% Safety Stock: <b>${ss.toFixed(1)}</b> · Reorder Point (ROP): <b>${rop.toFixed(1)} units</b>`;};
    ['stD','stS','stH','stL'].forEach(id=>document.getElementById(id).oninput=go); go();
  } else if(kind==='churn'){
    labBody.innerHTML=`<div class="lab-grid"><label>Usage Drop (%)<input id="chU" type="number" value="55"/></label><label>Support Tickets (30d)<input id="chT" type="number" value="5"/></label><label>NPS (0–10)<input id="chN" type="number" min="0" max="10" value="3"/></label><label>MRR (₹)<input id="chM" type="number" value="65000"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const z=-2.2+0.045*+chU.value+0.28*+chT.value-0.26*(+chN.value-5)+0.7, p=1/(1+Math.exp(-z)), tier=p>=0.7?'CRITICAL':p>=0.42?'AT_RISK':'HEALTHY'; lRes.innerHTML=`Churn Probability: <b>${(p*100).toFixed(1)}% (${tier})</b> · ARR at Risk: <b>₹${Math.round(+chM.value*12*p).toLocaleString('en-IN')}</b>`;};
    ['chU','chT','chN','chM'].forEach(id=>document.getElementById(id).oninput=go); go();
  } else if(kind==='disaster'){
    labBody.innerHTML=`<div class="lab-grid"><label>Rainfall (mm)<input id="dsR" type="number" value="150"/></label><label>River Level (%)<input id="dsV" type="number" value="82"/></label><label>Wind (km/h)<input id="dsW" type="number" value="105"/></label><label>Seismic Mag<input id="dsS" type="number" step="0.1" value="3.2"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const fl=Math.min(100,+dsR.value*0.42+ +dsV.value*0.58), cy=Math.min(100,Math.max(0,(+dsW.value-30)*0.95)), qk=Math.min(100,Math.max(0,(+dsS.value-2)*18)), comp=0.45*fl+0.30*cy+0.25*qk, lv=comp>=65?'RED_EVACUATE':comp>=42?'ORANGE_ALERT':'YELLOW_WATCH'; lRes.innerHTML=`Composite Risk: <b>${comp.toFixed(1)}/100 (${lv})</b> · Safe Route: <b>Z1 → Z3 → Z6 → Z9 → Z10</b>`;};
    ['dsR','dsV','dsW','dsS'].forEach(id=>document.getElementById(id).oninput=go); go();
  } else if(kind==='prompt'){
    labBody.innerHTML=`<div class="lab-grid"><label>Source RAG Context<input id="pbC" value="Solar microgrid reached 22.4% IRR and cut evening peak by 38%."/></label><label>Candidate LLM Answer<input id="pbR" value="Microgrid reached 22.4% IRR and cut evening peak by 38%."/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const stop=new Set(['the','and','for','with','by','is','of','in','to','a']); const ct=new Set((pbC.value.toLowerCase().match(/[a-z0-9]+/g)||[]).filter(w=>w.length>2&&!stop.has(w))); const rt=(pbR.value.toLowerCase().match(/[a-z0-9]+/g)||[]).filter(w=>w.length>2&&!stop.has(w)); const gr=Math.round((rt.filter(w=>ct.has(w)).length/Math.max(rt.length,1))*100); lRes.innerHTML=`RAG Groundedness: <b>${gr}%</b> · Hallucination Risk: <b>${100-gr}%</b> · Est. Tokens: <b>${Math.ceil((pbC.value.length+pbR.value.length)/3.9)}</b>`;};
    pbC.oninput=go; pbR.oninput=go; go();
  } else if(kind==='q10'){
    labBody.innerHTML=`<div class="lab-grid"><label>Storage Temp (°C)<input id="tIn" type="number" value="10"/></label><label>Hours Elapsed<input id="hIn" type="number" value="36"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const acc=2.4**((+tIn.value-4)/10), life=168/acc, rem=Math.max(0,life-+hIn.value), fr=Math.max(0,Math.min(100,rem/life*100)); lRes.innerHTML=`Milk Freshness: <b>${fr.toFixed(1)}%</b> · Remaining: <b>${rem.toFixed(1)} h</b> · Q₁₀ Decay: <b>${acc.toFixed(2)}×</b>`;};
    tIn.oninput=go; hIn.oninput=go; go();
  }
}

document.querySelectorAll('.ltab').forEach(b=>b.onclick=()=>{document.querySelectorAll('.ltab').forEach(x=>x.classList.remove('active'));b.classList.add('active');renderLab(b.dataset.lab);});
mClose.onclick=()=>modal.classList.add('hidden');
modal.onclick=(e)=>{if(e.target===modal)modal.classList.add('hidden');};
document.addEventListener('keydown',(e)=>{if(e.key==='Escape')modal.classList.add('hidden');});
csvBtn.onclick=()=>{
  const hdr=['ID','Title','Category','Port','Price Min (INR)','Price Max (INR)','Departments','Algorithm','Folder'];
  const rows=ALL.map(p=>[p.id,p.title,p.cat,p.port,p.price_min,p.price_max,p.depts,p.algo,p.folder].map(x=>`"${csvSafe(x).replace(/"/g,'""')}"`).join(','));
  const blob=new Blob([[hdr.join(','),...rows].join('\n')],{type:'text/csv;charset=utf-8'});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='trendy_20_college_projects_catalog.csv';a.click();URL.revokeObjectURL(a.href);
  showToast('Catalog CSV downloaded!');
};
copyInquiryBtn.onclick=()=>{
  const picked=ALL.filter(p=>SHORTLIST.has(p.id));
  const lines=picked.map(p=>`• #${p.id} ${p.title} (${p.cat}) — ₹${p.price_min.toLocaleString('en-IN')}–₹${p.price_max.toLocaleString('en-IN')}`);
  copyText(`Hi! I'm interested in these final-year college projects (with live demo, source code & 15-QA Viva report):\n${lines.join('\n')}\nDemo Hub: https://trendy-20-college-projects.vercel.app`,'Inquiry message copied!');
};
clearShortBtn.onclick=()=>{SHORTLIST.clear();updateShortlistBar();renderGrid();};
searchIn.oninput=renderGrid;
(async()=>{
  ALL=await (await fetch('catalog.json')).json();
  const cats=['All',...new Set(ALL.map(x=>x.cat))];
  chipBar.innerHTML=cats.map(c=>`<button class="chip ${c==='All'?'active':''}" data-cat="${esc(c)}">${esc(c)}</button>`).join('');
  document.querySelectorAll('.chip').forEach(ch=>ch.onclick=()=>{activeCat=ch.dataset.cat;document.querySelectorAll('.chip').forEach(x=>x.classList.remove('active'));ch.classList.add('active');renderGrid();});
  updateRev(); drawCategoryChart(); updateShortlistBar(); renderGrid(); renderLab('triage');
})();
