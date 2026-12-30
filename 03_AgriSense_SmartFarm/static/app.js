/* AgriSense SmartFarm — Offline Vanilla JS SPA (zero external dependencies) */
"use strict";

const state = {
  crops: [],
  features: {},
  presets: [],
  symptoms: [],
  plots: [],
  dashboard: null,
  lastRecommendation: null,
  currentSoil: {
    N: 82, P: 49, K: 41, temperature: 24.5, humidity: 83, ph: 6.4, rainfall: 230,
  },
  activePreset: "alluvial_delta",
};

const TAB_TITLES = {
  overview: ["Farm Overview", "Precision agriculture telemetry, soil NPK balance, and agronomic intelligence"],
  recommender: ["AI Crop Recommender", "Gaussian Naive Bayes classifier across 16 crops × 7 soil & climate parameters"],
  fertilizer: ["NPK Fertilizer Calculator", "Exact nutrient deficit solver for commercial DAP, Urea & MOP bags"],
  irrigation: ["Irrigation ET0 Planner", "FAO-56 Hargreaves evapotranspiration & 7-day water balance scheduler"],
  disease: ["Crop Disease Triage", "Rule-weighted symptom diagnosis with organic & chemical treatment plans"],
  plots: ["Saved Farm Plots", "Manage SQLite soil test records, export CSV reports & print advisories"],
};

const CHART_PALETTE = [
  "#2D6A4F", "#D97706", "#0EA5E9", "#52B788", "#92400E",
  "#40916C", "#F59E0B", "#0284C7", "#74C69D", "#B45309",
];

// Strictly escape all untrusted/dynamic text before HTML insertion
function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtINR(amount) {
  const num = Number(amount || 0);
  return "₹" + Math.round(num).toLocaleString("en-IN");
}

function fmtNum(val, digits = 1) {
  const num = Number(val || 0);
  return num.toLocaleString("en-IN", { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

let toastTimer = null;
function showToast(msg, isError = false) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.className = "toast" + (isError ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 3200);
}

async function apiFetch(url, options = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  const res = await fetch(url, Object.assign({}, options, { headers }));
  const text = await res.text();
  let data = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { error: "Unexpected server response." };
  }
  if (!res.ok) {
    throw new Error(data.error || `HTTP ${res.status}`);
  }
  return data;
}

// ---------- Navigation ----------
function switchTab(tabId) {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabId);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tabId}`);
  });
  const [title, subtitle] = TAB_TITLES[tabId] || TAB_TITLES.overview;
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("pageSubtitle").textContent = subtitle;
  if (tabId === "overview") refreshDashboard();
  if (tabId === "plots") refreshPlots();
}

// ---------- Custom Offline SVG Charts ----------
function renderGroupedNpkBars(containerId, items) {
  const container = document.getElementById(containerId);
  if (!container) return;
  if (!items || !items.length) {
    container.innerHTML = `<p class="card-desc">No plot records yet.</p>`;
    return;
  }
  const subset = items.slice(0, 7);
  const w = 540, h = 235, padL = 40, padR = 14, padT = 26, padB = 46;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;
  const maxVal = Math.max(120, ...subset.flatMap((d) => [d.N, d.P, d.K]));
  const groupW = chartW / subset.length;
  const barW = Math.min(13, (groupW - 14) / 3);

  let grid = "";
  for (let i = 0; i <= 4; i++) {
    const val = Math.round((maxVal / 4) * i);
    const y = padT + chartH - (chartH * i) / 4;
    grid += `<line x1="${padL}" y1="${y}" x2="${w - padR}" y2="${y}" stroke="#E5ECE2" stroke-width="1"/>`;
    grid += `<text x="${padL - 6}" y="${y + 4}" text-anchor="end" font-size="10" fill="#556657">${val}</text>`;
  }

  let bars = "";
  subset.forEach((d, idx) => {
    const cx = padL + idx * groupW + groupW / 2;
    const xStart = cx - (barW * 3 + 4) / 2;
    const vals = [
      { v: d.N, c: "#2D6A4F" },
      { v: d.P, c: "#D97706" },
      { v: d.K, c: "#0EA5E9" },
    ];
    vals.forEach((item, j) => {
      const bh = Math.max(2, (item.v / maxVal) * chartH);
      const bx = xStart + j * (barW + 2);
      const by = padT + chartH - bh;
      bars += `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="3" fill="${item.c}"><title>${esc(d.name)}: ${item.v} kg/ha</title></rect>`;
    });
    const label = d.crop.length > 9 ? d.crop.slice(0, 8) + "…" : d.crop;
    bars += `<text x="${cx.toFixed(1)}" y="${h - 24}" text-anchor="middle" font-size="10" font-weight="600" fill="#1C2A1E">${esc(label)}</text>`;
    bars += `<text x="${cx.toFixed(1)}" y="${h - 11}" text-anchor="middle" font-size="9" fill="#556657">pH ${fmtNum(d.ph, 1)}</text>`;
  });

  const legend = `
    <g transform="translate(${padL}, 12)">
      <rect width="10" height="10" rx="2" fill="#2D6A4F"/><text x="14" y="9" font-size="10.5" fill="#1C2A1E">N</text>
      <rect x="42" width="10" height="10" rx="2" fill="#D97706"/><text x="56" y="9" font-size="10.5" fill="#1C2A1E">P</text>
      <rect x="84" width="10" height="10" rx="2" fill="#0EA5E9"/><text x="98" y="9" font-size="10.5" fill="#1C2A1E">K</text>
    </g>`;

  container.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="NPK Grouped Bar Chart">${legend}${grid}${bars}</svg>`;
}

function renderRadarSvg(containerId, axes, strokeColor = "#2D6A4F", fillColor = "rgba(45,106,79,0.22)") {
  const container = document.getElementById(containerId);
  if (!container) return;
  const w = 320, h = 235, cx = w / 2, cy = h / 2 + 4, rMax = 76;
  const n = axes.length;

  const pt = (i, ratio) => {
    const angle = (Math.PI * 2 * i) / n - Math.PI / 2;
    return [cx + Math.cos(angle) * rMax * ratio, cy + Math.sin(angle) * rMax * ratio];
  };

  let webs = "";
  [0.25, 0.5, 0.75, 1.0].forEach((lvl) => {
    const pts = axes.map((_, i) => pt(i, lvl).map((v) => v.toFixed(1)).join(",")).join(" ");
    webs += `<polygon points="${pts}" fill="none" stroke="#DCE5D8" stroke-width="1"/>`;
  });

  let spokes = "";
  let labels = "";
  axes.forEach((a, i) => {
    const [x, y] = pt(i, 1.0);
    const [lx, ly] = pt(i, 1.24);
    spokes += `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="#DCE5D8" stroke-width="1"/>`;
    labels += `<text x="${lx.toFixed(1)}" y="${(ly + 3).toFixed(1)}" text-anchor="middle" font-size="10" font-weight="600" fill="#1C2A1E">${esc(a.label)}</text>`;
  });

  const dataPts = axes.map((a, i) => {
    const val = Math.max(0.06, Math.min(1, Number(a.value || 0)));
    return pt(i, val).map((v) => v.toFixed(1)).join(",");
  }).join(" ");

  let dots = "";
  axes.forEach((a, i) => {
    const val = Math.max(0.06, Math.min(1, Number(a.value || 0)));
    const [dx, dy] = pt(i, val);
    dots += `<circle cx="${dx.toFixed(1)}" cy="${dy.toFixed(1)}" r="3.4" fill="${strokeColor}" stroke="#FFF" stroke-width="1.4"><title>${esc(a.label)}: ${Math.round(val * 100)}%</title></circle>`;
  });

  container.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Radar Suitability Chart">
      ${webs}${spokes}
      <polygon points="${dataPts}" fill="${fillColor}" stroke="${strokeColor}" stroke-width="2"/>
      ${dots}${labels}
    </svg>`;
}

function renderDonutSvg(containerId, items) {
  const container = document.getElementById(containerId);
  if (!container) return;
  const total = items.reduce((s, d) => s + d.count, 0);
  if (!total) {
    container.innerHTML = `<p class="card-desc">No crop data available.</p>`;
    return;
  }
  const r = 56, cx = 82, cy = 88, circ = 2 * Math.PI * r;
  let offset = 0;
  let arcs = "";
  let legend = "";

  items.slice(0, 7).forEach((d, i) => {
    const frac = d.count / total;
    const len = frac * circ;
    const color = CHART_PALETTE[i % CHART_PALETTE.length];
    arcs += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${color}" stroke-width="22"
      stroke-dasharray="${len.toFixed(2)} ${circ.toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}"
      transform="rotate(-90 ${cx} ${cy})"><title>${esc(d.crop)}: ${d.count} plots</title></circle>`;
    offset += len;

    const ly = 26 + i * 20;
    legend += `
      <g transform="translate(166, ${ly})">
        <rect width="10" height="10" rx="2" fill="${color}" y="-8"/>
        <text x="16" y="1" font-size="11" fill="#1C2A1E" font-weight="600">${esc(d.crop)}</text>
        <text x="115" y="1" font-size="11" fill="#556657" text-anchor="end">${d.count}</text>
      </g>`;
  });

  container.innerHTML = `
    <svg viewBox="0 0 292 178" role="img" aria-label="Crop Mix Donut Chart">
      ${arcs}
      <text x="${cx}" y="${cy - 2}" text-anchor="middle" font-size="20" font-weight="800" fill="#1C2A1E">${total}</text>
      <text x="${cx}" y="${cy + 14}" text-anchor="middle" font-size="10" fill="#556657">Plots</text>
      ${legend}
    </svg>`;
}

function renderDeficitDivergingChart(containerId, balance) {
  const container = document.getElementById(containerId);
  if (!container) return;
  const rows = [
    { label: "Nitrogen (N)", val: Number(balance.N || 0) },
    { label: "Phosphorus (P)", val: Number(balance.P || 0) },
    { label: "Potassium (K)", val: Number(balance.K || 0) },
  ];
  const maxAbs = Math.max(40, ...rows.map((r) => Math.abs(r.val)));
  const w = 360, h = 190, midX = 205, halfW = 125;

  let body = `<line x1="${midX}" y1="24" x2="${midX}" y2="152" stroke="#1C2A1E" stroke-width="1.2" stroke-dasharray="3,2"/>`;
  body += `<text x="${midX - 60}" y="16" text-anchor="middle" font-size="10" fill="#2D6A4F" font-weight="700">← Surplus</text>`;
  body += `<text x="${midX + 60}" y="16" text-anchor="middle" font-size="10" fill="#D97706" font-weight="700">Deficit →</text>`;

  rows.forEach((r, idx) => {
    const y = 42 + idx * 42;
    const len = (Math.abs(r.val) / maxAbs) * halfW;
    const isDeficit = r.val >= 0;
    const x = isDeficit ? midX : midX - len;
    const color = isDeficit ? "#D97706" : "#2D6A4F";
    body += `<text x="12" y="${y + 14}" font-size="11.5" font-weight="600" fill="#1C2A1E">${esc(r.label)}</text>`;
    body += `<rect x="${x.toFixed(1)}" y="${y}" width="${Math.max(3, len).toFixed(1)}" height="20" rx="4" fill="${color}"/>`;
    const tx = isDeficit ? midX + len + 6 : midX - len - 6;
    const anchor = isDeficit ? "start" : "end";
    const signText = isDeficit ? `+${r.val.toFixed(0)}` : `${r.val.toFixed(0)}`;
    body += `<text x="${tx.toFixed(1)}" y="${y + 14}" text-anchor="${anchor}" font-size="10.5" font-weight="700" fill="${color}">${signText}</text>`;
  });

  body += `<text x="${w / 2}" y="176" text-anchor="middle" font-size="10" fill="#556657">Positive = kg/ha needed from fertilizer · Negative = soil surplus</text>`;
  container.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="NPK Deficit Surplus Chart">${body}</svg>`;
}

function renderWaterBalanceChart(containerId, data) {
  const container = document.getElementById(containerId);
  if (!container) return;
  const rows = [
    { label: "ET0 (Ref)", val: data.et0_mm_day, color: "#0EA5E9" },
    { label: "ETc (Crop)", val: data.etc_mm_day, color: "#0284C7" },
    { label: "Eff. Rain", val: data.effective_rainfall_mm_day, color: "#2D6A4F" },
    { label: "Net Irr.", val: data.net_irrigation_mm_day, color: "#D97706" },
  ];
  const maxVal = Math.max(4, ...rows.map((r) => r.val)) * 1.2;
  const w = 540, h = 155, padL = 90, padR = 64;
  const barArea = w - padL - padR;

  let body = "";
  rows.forEach((r, idx) => {
    const y = 20 + idx * 32;
    const bw = Math.max(4, (r.val / maxVal) * barArea);
    body += `<text x="${padL - 8}" y="${y + 15}" text-anchor="end" font-size="11.5" font-weight="600" fill="#1C2A1E">${esc(r.label)}</text>`;
    body += `<rect x="${padL}" y="${y}" width="${barArea}" height="20" rx="5" fill="#F0F4EC"/>`;
    body += `<rect x="${padL}" y="${y}" width="${bw.toFixed(1)}" height="20" rx="5" fill="${r.color}"/>`;
    body += `<text x="${padL + barArea + 8}" y="${y + 15}" font-size="11.5" font-weight="700" fill="#1C2A1E">${fmtNum(r.val, 2)} mm</text>`;
  });

  container.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Daily Water Balance">${body}</svg>`;
}

// ---------- Tab 1: Overview ----------
async function refreshDashboard() {
  try {
    const data = await apiFetch("/api/dashboard");
    state.dashboard = data;
    const k = data.kpis;
    document.getElementById("overviewKpis").innerHTML = `
      <div class="kpi-card">
        <span class="kpi-label">Monitored Plots</span>
        <strong class="kpi-value">${esc(k.total_plots)}</strong>
        <span class="kpi-meta">${fmtNum(k.total_acres, 1)} total acres · ${esc(k.crop_catalog_count)} crops</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Mean Soil NPK</span>
        <strong class="kpi-value">${Math.round(k.avg_n)}-${Math.round(k.avg_p)}-${Math.round(k.avg_k)}</strong>
        <span class="kpi-meta">kg/ha · Avg pH ${fmtNum(k.avg_ph, 2)}</span>
      </div>
      <div class="kpi-card amber">
        <span class="kpi-label">Avg Est. Net Profit</span>
        <strong class="kpi-value">${fmtINR(k.avg_profit_ha_inr)}</strong>
        <span class="kpi-meta">per hectare / season</span>
      </div>
      <div class="kpi-card water">
        <span class="kpi-label">Mean Daily ET0</span>
        <strong class="kpi-value">${fmtNum(k.avg_et0_mm, 2)} mm</strong>
        <span class="kpi-meta">${Math.round(k.total_liters_logged).toLocaleString("en-IN")} L logged</span>
      </div>
    `;

    renderGroupedNpkBars("overviewNpkBars", data.all_plots_npk);
    renderRadarSvg("overviewRadar", [
      { label: "N", value: k.avg_n / 150 },
      { label: "P", value: k.avg_p / 90 },
      { label: "K", value: k.avg_k / 120 },
      { label: "pH", value: Math.max(0, 1 - Math.abs(k.avg_ph - 6.5) / 2.5) },
      { label: "Humid.", value: k.avg_humidity / 100 },
    ]);
    renderDonutSvg("overviewDonut", data.crop_distribution);

    document.getElementById("overviewPlotsBody").innerHTML = data.recent_plots.map((p) => `
      <tr>
        <td><div class="cell-primary">${esc(p.plot_name)}</div><div class="cell-sub">${esc(p.farmer_name)}</div></td>
        <td>${esc(p.region)}</td>
        <td>${Math.round(p.N)}-${Math.round(p.P)}-${Math.round(p.K)}</td>
        <td><span class="badge badge-leaf">${esc(p.recommended_crop)}</span></td>
        <td>${fmtNum(p.expected_yield_t_ha, 2)} t/ha</td>
      </tr>
    `).join("") || `<tr><td colspan="5">No plots recorded.</td></tr>`;

    document.getElementById("overviewLogsBody").innerHTML = data.irrigation_logs.slice(0, 6).map((l) => `
      <tr>
        <td>${esc(l.log_date)}</td>
        <td class="cell-primary">${esc(l.crop_name)}</td>
        <td>${fmtNum(l.et0_mm, 2)} / ${fmtNum(l.etc_mm, 2)}</td>
        <td>${fmtNum(l.net_irr_mm, 2)} mm</td>
        <td>${Math.round(l.liters_applied).toLocaleString("en-IN")}</td>
      </tr>
    `).join("") || `<tr><td colspan="5">No irrigation logs yet.</td></tr>`;

    document.getElementById("overviewPricesBody").innerHTML = data.market_prices.map((pr) => {
      const badgeCls = pr.trend === "up" ? "badge-leaf" : pr.trend === "down" ? "badge-danger" : "badge-amber";
      const sym = pr.trend === "up" ? "▲ Up" : pr.trend === "down" ? "▼ Down" : "● Stable";
      return `
        <tr>
          <td class="cell-primary">${esc(pr.crop_name)}</td>
          <td>${esc(pr.season)}</td>
          <td>${fmtINR(pr.price_inr_per_quintal)}</td>
          <td>${fmtINR(pr.price_inr_per_tonne)}</td>
          <td><span class="badge ${badgeCls}">${sym}</span></td>
        </tr>`;
    }).join("");
  } catch (err) {
    showToast(`Failed to load dashboard: ${err.message}`, true);
  }
}

// ---------- Tab 2: AI Crop Recommender ----------
function buildRecommenderControls() {
  const presetsEl = document.getElementById("presetChips");
  presetsEl.innerHTML = state.presets.map((p) => `
    <button type="button" class="chip-btn ${p.id === state.activePreset ? "active" : ""}" data-preset="${esc(p.id)}" title="${esc(p.description)}">
      ${esc(p.name)}
    </button>
  `).join("");

  presetsEl.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const preset = state.presets.find((x) => x.id === btn.dataset.preset);
      if (!preset) return;
      state.activePreset = preset.id;
      Object.assign(state.currentSoil, preset.values);
      presetsEl.querySelectorAll(".chip-btn").forEach((b) => b.classList.toggle("active", b === btn));
      syncSlidersFromState();
      runRecommendation();
      showToast(`Loaded preset: ${preset.name}`);
    });
  });

  document.querySelectorAll("#recommenderForm .slider-group").forEach((grp) => {
    const key = grp.dataset.field;
    const meta = state.features[key];
    if (!meta) return;
    const val = state.currentSoil[key];
    grp.innerHTML = `
      <div class="slider-head">
        <label for="sl_${esc(key)}">${esc(meta.label)} <span class="cell-sub">(${esc(meta.unit)})</span></label>
        <input type="number" class="slider-num" id="num_${esc(key)}" min="${meta.min}" max="${meta.max}" step="${meta.step}" value="${val}" />
      </div>
      <input type="range" id="sl_${esc(key)}" min="${meta.min}" max="${meta.max}" step="${meta.step}" value="${val}" />
    `;
    const slider = grp.querySelector(`#sl_${key}`);
    const num = grp.querySelector(`#num_${key}`);
    slider.addEventListener("input", () => {
      num.value = slider.value;
      state.currentSoil[key] = parseFloat(slider.value);
      debouncedRecommend();
    });
    num.addEventListener("input", () => {
      const parsed = parseFloat(num.value);
      if (!Number.isNaN(parsed)) {
        slider.value = String(parsed);
        state.currentSoil[key] = parsed;
        debouncedRecommend();
      }
    });
  });
}

function syncSlidersFromState() {
  Object.keys(state.currentSoil).forEach((key) => {
    const sl = document.getElementById(`sl_${key}`);
    const num = document.getElementById(`num_${key}`);
    if (sl) sl.value = String(state.currentSoil[key]);
    if (num) num.value = String(state.currentSoil[key]);
  });
}

let recTimer = null;
function debouncedRecommend() {
  clearTimeout(recTimer);
  recTimer = setTimeout(runRecommendation, 140);
}

async function runRecommendation() {
  try {
    const areaHa = parseFloat(document.getElementById("recAreaHa").value) || 1.0;
    const payload = Object.assign({}, state.currentSoil, { top_k: 5, area_ha: areaHa });
    const data = await apiFetch("/api/recommend", { method: "POST", body: JSON.stringify(payload) });
    state.lastRecommendation = data;
    document.getElementById("recProbSumBadge").textContent = `Σp = ${Number(data.probability_sum).toFixed(4)}`;

    const listEl = document.getElementById("recResults");
    listEl.innerHTML = data.recommendations.map((r, i) => `
      <div class="rec-item ${i === 0 ? "rank-1" : ""}">
        <div class="rec-top">
          <div class="rec-name">
            <span>#${i + 1}</span>
            <span>${esc(r.emoji)} ${esc(r.name)}</span>
            <span class="badge ${i === 0 ? "badge-leaf" : "badge-amber"}">${esc(r.season)}</span>
          </div>
          <div>
            <strong>${fmtNum(r.confidence_pct, 2)}%</strong>
            <span class="rec-meta"> · Suit. ${fmtNum(r.suitability_score, 0)}%</span>
          </div>
        </div>
        <div class="prob-bar-track">
          <div class="prob-bar-fill" style="width: ${Math.max(2, Math.min(100, r.confidence_pct))}%"></div>
        </div>
        <div class="rec-meta" style="margin-top:5px;">
          ${esc(r.soil_preference)} · Est. ${fmtNum(r.yield_profit.expected_yield_t_ha, 2)} t/ha · Net ${fmtINR(r.yield_profit.economics_per_ha.net_profit_inr)}/ha
        </div>
      </div>
    `).join("");

    const top = data.recommendations[0];
    if (top) {
      document.getElementById("recRadarSubtitle").textContent = `${top.name} suitability vs optimum`;
      renderRadarSvg("recRadarChart", [
        { label: "N", value: top.feature_suitability.N },
        { label: "P", value: top.feature_suitability.P },
        { label: "K", value: top.feature_suitability.K },
        { label: "Temp", value: top.feature_suitability.temperature },
        { label: "Humid.", value: top.feature_suitability.humidity },
        { label: "pH", value: top.feature_suitability.ph },
        { label: "Rain", value: top.feature_suitability.rainfall },
      ]);

      const yp = top.yield_profit;
      const econ = yp.economics_per_ha;
      document.getElementById("recRoiBadge").textContent = `ROI ${fmtNum(econ.roi_pct, 1)}%`;
      document.getElementById("recYieldProfitBox").innerHTML = `
        <div class="yp-grid">
          <div class="yp-stat">
            <span>Predicted Yield</span>
            <strong>${fmtNum(yp.expected_yield_t_ha, 2)} t/ha</strong>
          </div>
          <div class="yp-stat">
            <span>Efficiency vs Max</span>
            <strong>${fmtNum(yp.yield_efficiency_pct, 1)}%</strong>
          </div>
          <div class="yp-stat">
            <span>Gross Revenue</span>
            <strong>${fmtINR(econ.gross_revenue_inr)}</strong>
          </div>
          <div class="yp-stat">
            <span>Net Profit (${areaHa} ha)</span>
            <strong style="color:${yp.net_profit_total_inr >= 0 ? "#2D6A4F" : "#DC2626"}">${fmtINR(yp.net_profit_total_inr)}</strong>
          </div>
          <div class="yp-stat">
            <span>Input Cost / ha</span>
            <strong>${fmtINR(econ.total_input_cost_inr)}</strong>
          </div>
          <div class="yp-stat">
            <span>Break-even Yield</span>
            <strong>${fmtNum(econ.breakeven_yield_t_ha, 2)} t/ha</strong>
          </div>
        </div>
        <div class="limiting-banner">
          <strong>Liebig Limiting Factor:</strong> ${esc(yp.limiting_factor.label)} is ${esc(yp.limiting_factor.status)} (score ${Math.round(yp.limiting_factor.score * 100)}%).
        </div>
      `;
    }
  } catch (err) {
    showToast(`Recommendation error: ${err.message}`, true);
  }
}

// ---------- Tab 3: Fertilizer ----------
async function runFertilizer(e) {
  if (e) e.preventDefault();
  try {
    const payload = {
      crop: document.getElementById("fertCrop").value,
      N: parseFloat(document.getElementById("fertN").value) || 0,
      P: parseFloat(document.getElementById("fertP").value) || 0,
      K: parseFloat(document.getElementById("fertK").value) || 0,
      area: parseFloat(document.getElementById("fertArea").value) || 1,
      area_unit: document.getElementById("fertUnit").value,
    };
    const data = await apiFetch("/api/fertilizer", { method: "POST", body: JSON.stringify(payload) });

    document.getElementById("fertSummaryText").textContent =
      `${data.crop.name} · ${data.area.value} ${data.area.unit} (${data.area.ha} ha) · Cost/ha: ${fmtINR(data.total_cost_per_ha_inr)} · Cost/acre: ${fmtINR(data.total_cost_per_acre_inr)}`;
    document.getElementById("fertTotalCostBadge").textContent = `Total ${fmtINR(data.total_cost_for_area_inr)}`;

    const d = data.dosage;
    document.getElementById("fertBagCards").innerHTML = `
      <div class="bag-card dap">
        <div class="bag-title">DAP (18-46-0)</div>
        <div class="bag-count">${d.DAP.bags_to_buy} <small style="font-size:13px;font-weight:600;">bags</small></div>
        <div class="bag-detail">${fmtNum(d.DAP.kg_for_area, 1)} kg (${fmtNum(d.DAP.bags_for_area, 2)} exact)</div>
        <div class="bag-detail"><strong>${fmtINR(d.DAP.cost_for_area_inr)}</strong> · ${fmtNum(d.DAP.kg_per_acre, 1)} kg/ac</div>
      </div>
      <div class="bag-card urea">
        <div class="bag-title">Urea (46% N)</div>
        <div class="bag-count">${d.UREA.bags_to_buy} <small style="font-size:13px;font-weight:600;">bags</small></div>
        <div class="bag-detail">${fmtNum(d.UREA.kg_for_area, 1)} kg (${fmtNum(d.UREA.bags_for_area, 2)} exact)</div>
        <div class="bag-detail"><strong>${fmtINR(d.UREA.cost_for_area_inr)}</strong> · ${fmtNum(d.UREA.kg_per_acre, 1)} kg/ac</div>
      </div>
      <div class="bag-card mop">
        <div class="bag-title">MOP (60% K₂O)</div>
        <div class="bag-count">${d.MOP.bags_to_buy} <small style="font-size:13px;font-weight:600;">bags</small></div>
        <div class="bag-detail">${fmtNum(d.MOP.kg_for_area, 1)} kg (${fmtNum(d.MOP.bags_for_area, 2)} exact)</div>
        <div class="bag-detail"><strong>${fmtINR(d.MOP.cost_for_area_inr)}</strong> · ${fmtNum(d.MOP.kg_per_acre, 1)} kg/ac</div>
      </div>
    `;

    document.getElementById("fertCreditNote").innerHTML =
      `<strong>Solver Balance:</strong> DAP supplies <strong>${fmtNum(data.n_credit_from_dap_kg_ha, 1)} kg/ha N</strong> as a co-nutrient, reducing Urea demand to <strong>${fmtNum(data.remaining_n_for_urea_kg_ha, 1)} kg/ha N</strong>. ` +
      esc(data.advisory_notes.join(" "));

    renderDeficitDivergingChart("fertDeficitChart", data.balance_kg_ha);

    document.getElementById("fertScheduleList").innerHTML = data.application_schedule.map((s) => `
      <div class="timeline-item">
        <strong>${esc(s.stage)}</strong>
        <span>${esc(s.instruction)}</span>
      </div>
    `).join("");
  } catch (err) {
    showToast(`Fertilizer solver error: ${err.message}`, true);
  }
}

// ---------- Tab 4: Irrigation ET0 ----------
async function runIrrigation(e) {
  if (e) e.preventDefault();
  try {
    const saveLog = document.getElementById("irrSaveLog").checked;
    const payload = {
      crop: document.getElementById("irrCrop").value,
      stage: document.getElementById("irrStage").value,
      temp_min: parseFloat(document.getElementById("irrTmin").value),
      temp_max: parseFloat(document.getElementById("irrTmax").value),
      humidity: parseFloat(document.getElementById("irrHumidity").value),
      rainfall: parseFloat(document.getElementById("irrRain").value) || 0,
      latitude: parseFloat(document.getElementById("irrLat").value),
      day_of_year: parseInt(document.getElementById("irrDoy").value, 10) || 165,
      area_acres: parseFloat(document.getElementById("irrArea").value) || 1,
      save_log: saveLog,
    };
    const data = await apiFetch("/api/irrigation", { method: "POST", body: JSON.stringify(payload) });

    document.getElementById("irrMethodText").textContent = `${data.status} · Method: ${data.method_recommended} · Kc=${data.crop.kc}`;
    const uBadge = document.getElementById("irrUrgencyBadge");
    uBadge.textContent = `${data.urgency} Priority`;
    uBadge.className = "badge " + (data.urgency === "High" ? "badge-danger" : data.urgency === "Moderate" ? "badge-amber" : "badge-water");

    document.getElementById("irrMetricsGrid").innerHTML = `
      <div class="metric-box">
        <span>ET0 (Ref)</span>
        <strong>${fmtNum(data.et0_mm_day, 2)} mm</strong>
      </div>
      <div class="metric-box">
        <span>ETc (Crop)</span>
        <strong>${fmtNum(data.etc_mm_day, 2)} mm</strong>
      </div>
      <div class="metric-box accent">
        <span>Net Water / Acre</span>
        <strong>${Math.round(data.liters_per_acre_day).toLocaleString("en-IN")} L</strong>
      </div>
      <div class="metric-box">
        <span>Interval</span>
        <strong>Every ${esc(data.recommended_interval_days)}d</strong>
      </div>
    `;

    renderWaterBalanceChart("irrWaterChart", data);

    document.getElementById("irrScheduleBody").innerHTML = data.seven_day_schedule.map((d) => {
      const cls = d.action === "Irrigate" ? "badge-water" : d.action.startsWith("Skip") ? "badge-leaf" : "badge-amber";
      return `
        <tr>
          <td class="cell-primary">${esc(d.day)}</td>
          <td>${fmtNum(d.etc_mm, 2)}</td>
          <td>${fmtNum(d.rain_mm, 1)}</td>
          <td>${fmtNum(d.effective_rain_mm, 2)}</td>
          <td><strong>${fmtNum(d.net_irr_mm, 2)}</strong></td>
          <td>${Math.round(d.liters_per_acre).toLocaleString("en-IN")}</td>
          <td><span class="badge ${cls}">${esc(d.action)}</span></td>
        </tr>`;
    }).join("");

    if (saveLog && data.saved_log) {
      document.getElementById("irrSaveLog").checked = false;
      showToast("Irrigation event saved to farm history!");
    }
  } catch (err) {
    showToast(`Irrigation error: ${err.message}`, true);
  }
}

// ---------- Tab 5: Disease Triage ----------
function buildSymptomChips() {
  const el = document.getElementById("symptomChips");
  const defaults = new Set(["spots", "blight"]);
  el.innerHTML = state.symptoms.map((s) => `
    <label class="sym-chip ${defaults.has(s.id) ? "checked" : ""}">
      <input type="checkbox" value="${esc(s.id)}" ${defaults.has(s.id) ? "checked" : ""} />
      <span>${esc(s.icon)}</span>
      <span>${esc(s.label)}</span>
    </label>
  `).join("");
  el.querySelectorAll(".sym-chip input").forEach((inp) => {
    inp.addEventListener("change", () => {
      inp.closest(".sym-chip").classList.toggle("checked", inp.checked);
    });
  });
}

async function runDiseaseTriage(e) {
  if (e) e.preventDefault();
  try {
    const selected = Array.from(document.querySelectorAll("#symptomChips input:checked")).map((i) => i.value);
    if (!selected.length) {
      showToast("Select at least one visible symptom.", true);
      return;
    }
    const payload = {
      crop: document.getElementById("disCrop").value,
      symptoms: selected,
      humidity: parseFloat(document.getElementById("disHumidity").value) || 65,
      temperature: parseFloat(document.getElementById("disTemp").value) || 25,
    };
    const data = await apiFetch("/api/disease", { method: "POST", body: JSON.stringify(payload) });

    document.getElementById("disSummaryText").textContent =
      `${data.crop.emoji} ${data.crop.name} · ${data.symptoms_checked.length} symptoms checked · RH ${data.environment.humidity_pct}%, ${data.environment.temperature_c}°C`;

    const sevBadge = document.getElementById("disSeverityBadge");
    sevBadge.textContent = `${data.primary_severity} Severity`;
    sevBadge.className = "badge " + (["Critical", "High"].includes(data.primary_severity) ? "badge-danger" : data.primary_severity === "Moderate" ? "badge-amber" : "badge-leaf");

    document.getElementById("diseaseResults").innerHTML = data.matches.map((m, idx) => {
      const mSev = ["Critical", "High"].includes(m.severity) ? "badge-danger" : m.severity === "Moderate" ? "badge-amber" : "badge-leaf";
      return `
        <div class="disease-card ${idx === 0 ? "top-match" : ""}">
          <div class="disease-head">
            <div>
              <h3>#${idx + 1} ${esc(m.name)}</h3>
              <div class="cell-sub">${esc(m.pathogen)} ${m.climate_conducive ? "· ⚠ Climate favorable" : ""} ${m.crop_specific ? "· Crop-specific match" : "· General match"}</div>
            </div>
            <div style="text-align:right;">
              <span class="badge ${mSev}">${esc(m.severity)}</span>
              <div class="cell-primary" style="margin-top:3px;">${fmtNum(m.confidence_pct, 1)}% match</div>
            </div>
          </div>
          <div class="prob-bar-track" style="margin-bottom:8px;">
            <div class="prob-bar-fill" style="width:${Math.min(100, m.confidence_pct)}%; background:${idx === 0 ? "#D97706" : "#52B788"};"></div>
          </div>
          <p class="card-desc" style="color:#1C2A1E;">${esc(m.description)}</p>
          <div class="treatment-grid">
            <div class="treat-box organic">
              <strong>Organic / Bio-Control</strong>
              ${esc(m.organic_treatment)}
            </div>
            <div class="treat-box chemical">
              <strong>Chemical Control</strong>
              ${esc(m.chemical_treatment)}
            </div>
          </div>
          <div class="cell-sub" style="margin-top:8px;"><strong>Prevention:</strong> ${esc(m.prevention)}</div>
        </div>
      `;
    }).join("");

    document.getElementById("disDisclaimer").textContent = data.disclaimer;
  } catch (err) {
    showToast(`Disease triage error: ${err.message}`, true);
  }
}

// ---------- Tab 6: Farm Plots CRUD ----------
async function refreshPlots() {
  try {
    const search = document.getElementById("plotSearchInput").value.trim();
    const region = document.getElementById("plotRegionFilter").value.trim();
    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (region) params.set("region", region);
    const data = await apiFetch(`/api/plots?${params.toString()}`);
    state.plots = data.plots;

    const tbody = document.getElementById("plotsTableBody");
    tbody.innerHTML = data.plots.map((p) => `
      <tr>
        <td><div class="cell-primary">${esc(p.plot_name)}</div><div class="cell-sub">${esc(p.farmer_name)}</div></td>
        <td><div>${esc(p.region)}</div><div class="cell-sub">${esc(p.soil_type)}</div></td>
        <td>${fmtNum(p.area_acres, 1)}</td>
        <td>${Math.round(p.N)}-${Math.round(p.P)}-${Math.round(p.K)}</td>
        <td>${fmtNum(p.temperature, 1)}°C / ${Math.round(p.humidity)}% / ${fmtNum(p.ph, 1)}</td>
        <td>${Math.round(p.rainfall)} mm</td>
        <td><span class="badge badge-leaf">${esc(p.recommended_crop)}</span><div class="cell-sub">${fmtNum(p.confidence_pct, 1)}% conf.</div></td>
        <td><div>${fmtNum(p.expected_yield_t_ha, 2)} t/ha</div><div class="cell-sub">${fmtINR(p.est_net_profit_ha)}/ha</div></td>
        <td class="no-print">
          <div class="row-actions">
            <button type="button" class="btn btn-ghost btn-sm" data-action="load" data-id="${p.id}">AI</button>
            <button type="button" class="btn btn-ghost btn-sm" data-action="edit" data-id="${p.id}">Edit</button>
            <button type="button" class="btn btn-danger-ghost btn-sm" data-action="delete" data-id="${p.id}">Del</button>
          </div>
        </td>
      </tr>
    `).join("") || `<tr><td colspan="9">No matching farm plots found.</td></tr>`;
  } catch (err) {
    showToast(`Failed to load plots: ${err.message}`, true);
  }
}

function openPlotModal(plot = null) {
  document.getElementById("plotModalTitle").textContent = plot ? `Edit Plot #${plot.id}` : "Add Farm Plot";
  document.getElementById("plotIdField").value = plot ? String(plot.id) : "";
  document.getElementById("plotNameField").value = plot ? plot.plot_name : "";
  document.getElementById("plotFarmerField").value = plot ? plot.farmer_name : "";
  document.getElementById("plotRegionField").value = plot ? plot.region : "";
  document.getElementById("plotSoilField").value = plot ? plot.soil_type : "Loamy";
  document.getElementById("plotAreaField").value = plot ? plot.area_acres : 2.5;
  document.getElementById("plotNField").value = plot ? plot.N : state.currentSoil.N;
  document.getElementById("plotPField").value = plot ? plot.P : state.currentSoil.P;
  document.getElementById("plotKField").value = plot ? plot.K : state.currentSoil.K;
  document.getElementById("plotTempField").value = plot ? plot.temperature : state.currentSoil.temperature;
  document.getElementById("plotHumField").value = plot ? plot.humidity : state.currentSoil.humidity;
  document.getElementById("plotPhField").value = plot ? plot.ph : state.currentSoil.ph;
  document.getElementById("plotRainField").value = plot ? plot.rainfall : state.currentSoil.rainfall;
  document.getElementById("plotNotesField").value = plot ? plot.notes : "";
  document.getElementById("plotModal").classList.remove("hidden");
}

function closePlotModal() {
  document.getElementById("plotModal").classList.add("hidden");
}

async function handleSavePlot(e) {
  e.preventDefault();
  const id = document.getElementById("plotIdField").value.trim();
  const payload = {
    plot_name: document.getElementById("plotNameField").value.trim(),
    farmer_name: document.getElementById("plotFarmerField").value.trim() || "Farm Owner",
    region: document.getElementById("plotRegionField").value.trim() || "General",
    soil_type: document.getElementById("plotSoilField").value.trim() || "Loamy",
    area_acres: parseFloat(document.getElementById("plotAreaField").value),
    N: parseFloat(document.getElementById("plotNField").value),
    P: parseFloat(document.getElementById("plotPField").value),
    K: parseFloat(document.getElementById("plotKField").value),
    temperature: parseFloat(document.getElementById("plotTempField").value),
    humidity: parseFloat(document.getElementById("plotHumField").value),
    ph: parseFloat(document.getElementById("plotPhField").value),
    rainfall: parseFloat(document.getElementById("plotRainField").value),
    notes: document.getElementById("plotNotesField").value.trim(),
  };
  try {
    if (id) {
      const updated = await apiFetch(`/api/plots/${id}`, { method: "PUT", body: JSON.stringify(payload) });
      showToast(`Updated "${updated.plot_name}" → AI Crop: ${updated.recommended_crop}`);
    } else {
      const created = await apiFetch("/api/plots", { method: "POST", body: JSON.stringify(payload) });
      showToast(`Saved "${created.plot_name}" → AI Crop: ${created.recommended_crop}`);
    }
    closePlotModal();
    refreshPlots();
    refreshDashboard();
  } catch (err) {
    showToast(`Save failed: ${err.message}`, true);
  }
}

function populateCropSelects() {
  const optionsHtml = state.crops.map((c) => `<option value="${esc(c.id)}">${esc(c.emoji)} ${esc(c.name)} (${esc(c.season)})</option>`).join("");
  ["fertCrop", "irrCrop", "disCrop"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = optionsHtml;
  });
  document.getElementById("disCrop").value = "rice";
}

// ---------- Bootstrap ----------
async function initApp() {
  // Wire navigation
  document.getElementById("navList").addEventListener("click", (e) => {
    const btn = e.target.closest(".nav-item");
    if (btn && btn.dataset.tab) switchTab(btn.dataset.tab);
  });
  document.querySelectorAll("[data-goto]").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.goto));
  });

  document.getElementById("printAdvisoryBtn").addEventListener("click", () => window.print());
  document.getElementById("quickAddPlotBtn").addEventListener("click", () => openPlotModal(null));
  document.getElementById("newPlotModalBtn").addEventListener("click", () => openPlotModal(null));
  document.getElementById("closePlotModalBtn").addEventListener("click", closePlotModal);
  document.getElementById("cancelPlotModalBtn").addEventListener("click", closePlotModal);
  document.getElementById("plotForm").addEventListener("submit", handleSavePlot);
  document.getElementById("plotModal").addEventListener("click", (e) => {
    if (e.target.id === "plotModal") closePlotModal();
  });

  document.getElementById("recommenderForm").addEventListener("submit", (e) => {
    e.preventDefault();
    runRecommendation();
  });
  document.getElementById("sendToFertBtn").addEventListener("click", () => {
    const top = state.lastRecommendation?.recommendations?.[0];
    if (top) {
      document.getElementById("fertCrop").value = top.crop_id;
      document.getElementById("fertN").value = state.currentSoil.N;
      document.getElementById("fertP").value = state.currentSoil.P;
      document.getElementById("fertK").value = state.currentSoil.K;
    }
    switchTab("fertilizer");
    runFertilizer();
  });
  document.getElementById("saveRecAsPlotBtn").addEventListener("click", () => openPlotModal(null));

  document.getElementById("fertilizerForm").addEventListener("submit", runFertilizer);
  document.getElementById("irrigationForm").addEventListener("submit", runIrrigation);
  document.getElementById("diseaseForm").addEventListener("submit", runDiseaseTriage);

  let searchTimer = null;
  const triggerSearch = () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(refreshPlots, 180);
  };
  document.getElementById("plotSearchInput").addEventListener("input", triggerSearch);
  document.getElementById("plotRegionFilter").addEventListener("input", triggerSearch);

  document.getElementById("plotsTableBody").addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    const plot = state.plots.find((p) => p.id === id);
    if (!plot) return;

    if (btn.dataset.action === "edit") {
      openPlotModal(plot);
    } else if (btn.dataset.action === "load") {
      state.currentSoil = {
        N: plot.N, P: plot.P, K: plot.K,
        temperature: plot.temperature, humidity: plot.humidity,
        ph: plot.ph, rainfall: plot.rainfall,
      };
      syncSlidersFromState();
      switchTab("recommender");
      runRecommendation();
      showToast(`Loaded "${plot.plot_name}" into AI Recommender`);
    } else if (btn.dataset.action === "delete") {
      if (!confirm(`Delete farm plot "${plot.plot_name}"? This cannot be undone.`)) return;
      try {
        await apiFetch(`/api/plots/${id}`, { method: "DELETE" });
        showToast(`Deleted "${plot.plot_name}"`);
        refreshPlots();
        refreshDashboard();
      } catch (err) {
        showToast(`Delete failed: ${err.message}`, true);
      }
    }
  });

  // Load metadata & initial views
  try {
    const [cropData, symData] = await Promise.all([apiFetch("/api/crops"), apiFetch("/api/symptoms")]);
    state.crops = cropData.crops;
    state.features = cropData.features;
    state.presets = cropData.presets;
    state.symptoms = symData.symptoms;

    populateCropSelects();
    buildRecommenderControls();
    buildSymptomChips();

    await Promise.all([
      refreshDashboard(),
      runRecommendation(),
      runFertilizer(),
      runIrrigation(),
      runDiseaseTriage(),
      refreshPlots(),
    ]);
  } catch (err) {
    showToast(`Initialization failed: ${err.message}`, true);
  }
}

document.addEventListener("DOMContentLoaded", initApp);
