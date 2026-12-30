const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const inr = (n) => '₹' + Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 });
async function api(u, o) { const r = await fetch(u, o); const d = await r.json(); if (!r.ok) throw new Error(d.error || 'Error'); return d; }

function svgLineChart(series, labels, w = 640, h = 190) {
  const pad = 34, all = series.flatMap((s) => s.vals);
  const minV = Math.min(0, ...all), maxV = Math.max(1, ...all);
  const x = (i) => pad + (i / Math.max(labels.length - 1, 1)) * (w - pad * 2);
  const y = (v) => h - pad - ((v - minV) / Math.max(maxV - minV, 1)) * (h - pad * 2);
  const zeroY = y(0);
  const paths = series.map((s) => `<polyline fill="none" stroke="${s.color}" stroke-width="2.4" points="${s.vals.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ')}"/>`).join('');
  const legend = series.map((s, i) => `<g transform="translate(${pad + i * 130}, 14)"><rect width="10" height="4" fill="${s.color}"/><text x="14" y="5" font-size="11" fill="#334155">${esc(s.name)}</text></g>`).join('');
  return `<svg viewBox="0 0 ${w} ${h}" width="100%" xmlns="http://www.w3.org/2000/svg"><line x1="${pad}" y1="${zeroY}" x2="${w-pad}" y2="${zeroY}" stroke="#CBD5E1" stroke-dasharray="4 3"/>${paths}${legend}<text x="${pad}" y="${h-8}" font-size="10" fill="#64748B">${esc(labels[0])}</text><text x="${w-pad-26}" y="${h-8}" font-size="10" fill="#64748B">${esc(labels[labels.length-1])}</text></svg>`;
}

function getFormPayload() {
  const fd = Object.fromEntries(new FormData(document.getElementById('simForm')).entries());
  for (const k of ['monthly_kwh','array_kw','battery_kwh','tariff_inr','export_rate_inr','subsidy_pct']) fd[k] = Number(fd[k]);
  return fd;
}

async function runSim() {
  const d = await api('/api/simulate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(getFormPayload()) });
  document.getElementById('simSummary').innerHTML = `
    <div class="pill"><small>Net CAPEX</small><b>${inr(d.net_capex_inr)}</b></div>
    <div class="pill"><small>Year-1 Savings</small><b>${inr(d.year1_savings_inr)}</b></div>
    <div class="pill"><small>Payback / IRR</small><b>${d.payback_years} yrs · ${d.irr_pct}%</b></div>
    <div class="pill"><small>25-Yr NPV</small><b>${inr(d.npv_inr)}</b></div>
    <div class="pill"><small>Self-Consumption</small><b>${d.self_consumption_pct}%</b></div>
    <div class="pill"><small>Peak Shaving / CO₂</small><b>${d.peak_shaving_pct}% · ${d.co2_saved_tons_25y}t</b></div>`;
  document.getElementById('chart24h').innerHTML = svgLineChart([
    { name: 'Solar kW', color: '#D97706', vals: d.hourly.map((x) => x.solar_kw) },
    { name: 'Load kW', color: '#0F172A', vals: d.hourly.map((x) => x.load_kw) },
    { name: 'Grid Import', color: '#0284C7', vals: d.hourly.map((x) => x.grid_import_kw) },
  ], d.hourly.map((x) => `${x.hour}:00`));
  document.getElementById('chart25y').innerHTML = svgLineChart([
    { name: 'Cumulative ₹', color: '#0F766E', vals: d.yearly.map((x) => x.cumulative_inr) },
  ], d.yearly.map((x) => `Yr ${x.year}`));
}

async function loadDash() {
  const d = await api('/api/dashboard');
  document.getElementById('kCap').textContent = `${d.total_kw} kW`;
  document.getElementById('kIrr').textContent = `${d.avg_irr_pct}%`;
  document.getElementById('kPay').textContent = `${d.avg_payback_years} yrs`;
  document.getElementById('kCo2').textContent = `${d.total_co2_tons} t`;
  document.getElementById('quoteRows').innerHTML = d.quotes.map((q) => `<tr><td><strong>${esc(q.site_name)}</strong></td><td>${esc(q.city)}</td><td>${q.array_kw} kW / ${q.battery_kwh} kWh</td><td>${inr(q.net_capex_inr)}</td><td>${inr(q.year1_savings_inr)}</td><td>${q.payback_years} yrs</td><td><b>${q.irr_pct}%</b></td><td>${q.co2_saved_tons_25y} t</td><td><button class="btn del" data-del="${q.id}">Delete</button></td></tr>`).join('');
  document.querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => { await api(`/api/quotes/${b.dataset.del}`, { method: 'DELETE' }); loadDash(); });
}

document.getElementById('simForm').addEventListener('submit', (e) => { e.preventDefault(); runSim(); });
document.getElementById('saveBtn').addEventListener('click', async () => { await api('/api/quotes', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(getFormPayload()) }); loadDash(); });
(async () => {
  const c = await api('/api/cities');
  document.getElementById('citySel').innerHTML = Object.keys(c.cities).map((k) => `<option>${esc(k)}</option>`).join('');
  await loadDash(); await runSim();
})();
