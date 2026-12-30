const esc=(s)=>String(s??'').replace(/[&<>"']/g,(c)=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const REPO='https://github.com/sairambn/trendy-20-college-projects/tree/main/';
let ALL=[], activeCat='All';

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
  grid.innerHTML=list.map(p=>`
    <article class="pcard">
      <div class="p-top"><span class="num">#${p.id} · ${esc(p.cat)}</span><span class="price">₹${(p.price_min/1000).toFixed(0)}k–₹${(p.price_max/1000).toFixed(0)}k</span></div>
      <h3>${esc(p.title)}</h3>
      <p class="sub">${esc(p.subtitle)}</p>
      <div class="algo"><b>Core Engine:</b> ${esc(p.algo)}</div>
      <div class="meta-row"><span>${esc(p.depts)}</span><span class="pass">✓ Verified</span></div>
      <div class="p-actions">
        <button class="btn primary sm" data-open="${p.id}">Viva &amp; Run Guide</button>
        <a class="btn ghost sm" href="${REPO}${esc(p.folder)}" target="_blank" rel="noopener">Source ↗</a>
      </div>
    </article>`).join('');
  document.querySelectorAll('[data-open]').forEach(b=>b.onclick=()=>{
    const p=ALL.find(x=>x.id===b.dataset.open);
    mContent.innerHTML=`
      <span class="num">#${p.id} · ${esc(p.cat)} · Port ${p.port}</span>
      <h2 style="margin:10px 0 4px">${esc(p.title)}</h2>
      <p class="muted">${esc(p.subtitle)}</p>
      <p><b>Target Departments:</b> ${esc(p.depts)}<br><b>Recommended Sale Price:</b> ₹${p.price_min.toLocaleString('en-IN')} – ₹${p.price_max.toLocaleString('en-IN')}</p>
      <p><b>Core Algorithm:</b> ${esc(p.algo)}</p>
      <p><b>30-Second Viva Wow Moment:</b> ${esc(p.wow)}</p>
      <p><b>Run Full SQLite App Locally:</b></p>
      <pre>git clone https://github.com/sairambn/trendy-20-college-projects.git
cd trendy-20-college-projects/${esc(p.folder)}
python -m app.server --port ${p.port}
# or double-click start.bat on Windows</pre>
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        <a class="btn primary sm" href="${REPO}${esc(p.folder)}/PROJECT_REPORT.md" target="_blank" rel="noopener">PROJECT_REPORT.md ↗</a>
        <a class="btn secondary sm" href="${REPO}${esc(p.folder)}/MONETIZATION.md" target="_blank" rel="noopener">MONETIZATION.md ↗</a>
        <a class="btn ghost sm" href="${REPO}${esc(p.folder)}" target="_blank" rel="noopener">Folder on GitHub ↗</a>
      </div>`;
    modal.classList.remove('hidden');
  });
}

function renderLab(kind){
  if(kind==='phish'){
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
  } else if(kind==='q10'){
    labBody.innerHTML=`<div class="lab-grid"><label>Storage Temp (°C)<input id="tIn" type="number" value="10"/></label><label>Hours Elapsed<input id="hIn" type="number" value="36"/></label></div><div id="lRes" class="lab-res"></div>`;
    const go=()=>{const acc=2.4**((+tIn.value-4)/10), life=168/acc, rem=Math.max(0,life-+hIn.value), fr=Math.max(0,Math.min(100,rem/life*100)); lRes.innerHTML=`Milk Freshness: <b>${fr.toFixed(1)}%</b> · Remaining: <b>${rem.toFixed(1)} h</b> · Q₁₀ Decay: <b>${acc.toFixed(2)}×</b>`;};
    tIn.oninput=go; hIn.oninput=go; go();
  }
}

document.querySelectorAll('.ltab').forEach(b=>b.onclick=()=>{document.querySelectorAll('.ltab').forEach(x=>x.classList.remove('active'));b.classList.add('active');renderLab(b.dataset.lab);});
mClose.onclick=()=>modal.classList.add('hidden');
modal.onclick=(e)=>{if(e.target===modal)modal.classList.add('hidden');};
searchIn.oninput=renderGrid;
(async()=>{
  ALL=await (await fetch('catalog.json')).json();
  const cats=['All',...new Set(ALL.map(x=>x.cat))];
  chipBar.innerHTML=cats.map(c=>`<button class="chip ${c==='All'?'active':''}" data-cat="${esc(c)}">${esc(c)}</button>`).join('');
  document.querySelectorAll('.chip').forEach(ch=>ch.onclick=()=>{activeCat=ch.dataset.cat;document.querySelectorAll('.chip').forEach(x=>x.classList.remove('active'));ch.classList.add('active');renderGrid();});
  updateRev(); renderGrid(); renderLab('phish');
})();
