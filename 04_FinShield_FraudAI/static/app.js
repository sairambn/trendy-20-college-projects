/* FinShield FraudAI — Offline Executive SPA (Zero CDN / XSS-Safe DOM) */
"use strict";

const state = {
  activeTab: "dashboard",
  presets: { locations: [], mcc_catalog: {}, scenarios: [] },
  customers: [],
  dashboard: null,
  queueTxns: [],
  currentTx: null,
  lastEval: null,
};

const TAB_META = {
  dashboard: ["Command Dashboard", "Real-time multi-signal ensemble telemetry, geo-velocity monitoring, and explainable risk scoring"],
  simulator: ["Live Transaction Simulator", "Stress-test Haversine impossible travel, MAD Z-score anomalies, card-testing bursts & XAI reason codes"],
  queue: ["Investigation Queue", "Triage flagged transactions, inspect explainability telemetry, and log analyst decisions"],
  lab: ["Threshold & ROC/AUC Lab", "Simulate decision thresholds interactively across Confusion Matrix, exact ROC-AUC, and INR ROI"],
  customers: ["Customer Risk Profiles", "Historical spend medians, MAD dispersion, circadian hours, home geo coords & known devices"],
};

/* ---------- Utilities (Strict XSS-Safe) ---------- */
function escapeHtml(value) {
  const s = value === null || value === undefined ? "" : String(value);
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function fmtINR(num) {
  const n = Number(num) || 0;
  return "₹" + n.toLocaleString("en-IN", { maximumFractionDigits: 0 });
}

function fmtPct(num, digits = 1) {
  return ((Number(num) || 0) * 100).toFixed(digits) + "%";
}

function fmtTs(iso) {
  if (!iso) return "—";
  return String(iso).replace("T", " ").replace("Z", " UTC").slice(0, 19);
}

function showToast(msg, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.toggle("error", !!isError);
  el.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.add("hidden"), 3400);
}

async function apiJson(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `HTTP ${res.status}`);
  }
  return data;
}

function tierColor(tier) {
  if (tier === "BLOCK") return "#F43F5E";
  if (tier === "MANUAL_REVIEW") return "#F59E0B";
  if (tier === "STEP_UP_OTP") return "#38BDF8";
  return "#10B981";
}

/* ---------- Tab Navigation ---------- */
function switchTab(tabId) {
  if (!TAB_META[tabId]) return;
  state.activeTab = tabId;
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabId));
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabId}`));
  document.getElementById("page-title").textContent = TAB_META[tabId][0];
  document.getElementById("page-subtitle").textContent = TAB_META[tabId][1];

  if (tabId === "dashboard") loadDashboard();
  if (tabId === "queue") loadQueue();
  if (tabId === "lab") loadEvaluation();
  if (tabId === "customers") loadCustomers();
}

/* ---------- Initialization ---------- */
async function bootstrap() {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });
  document.querySelectorAll("[data-goto]").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.goto));
  });

  document.getElementById("btn-refresh").addEventListener("click", () => {
    refreshActiveTab();
    showToast("Telemetry refreshed from SQLite.");
  });
  document.getElementById("btn-print").addEventListener("click", () => {
    document.getElementById("print-timestamp").textContent =
      `Generated: ${new Date().toISOString().replace("T", " ").slice(0, 19)} UTC · Active View: ${TAB_META[state.activeTab][0]}`;
    window.print();
  });

  // Load presets & customers once
  const [presets, custData] = await Promise.all([
    apiJson("/api/presets"),
    apiJson("/api/customers"),
  ]);
  state.presets = presets;
  state.customers = custData.customers || [];

  initSimulator();
  initQueueControls();
  initLabControls();
  initModal();

  await Promise.all([loadDashboard(), loadEvaluation(), loadQueue()]);
  previewScore();
}

function refreshActiveTab() {
  loadDashboard();
  if (state.activeTab === "queue") loadQueue();
  if (state.activeTab === "lab") loadEvaluation();
  if (state.activeTab === "customers") loadCustomers();
}

/* ---------- TAB 1: Dashboard ---------- */
async function loadDashboard() {
  const data = await apiJson("/api/dashboard");
  state.dashboard = data;
  const k = data.kpis;
  document.getElementById("nav-open-badge").textContent = String(k.open_cases);

  const kpis = [
    { label: "Total Volume Monitored", val: fmtINR(k.total_volume_inr), foot: `${k.total_transactions} scored txns · ${k.total_customers} profiles`, color: "#38BDF8" },
    { label: "Fraud Exposure Blocked", val: fmtINR(k.blocked_volume_inr), foot: `${k.fraud_count} labeled fraud cases`, color: "#F43F5E" },
    { label: "Open Review Alerts", val: String(k.open_cases), foot: `${k.impossible_travel_alerts} impossible travel flags`, color: "#F59E0B" },
    { label: "Model ROC-AUC", val: k.model_auc.toFixed(3), foot: `F1 ${k.model_f1.toFixed(3)} at threshold 55`, color: "#10B981" },
    { label: "Avg Ensemble Score", val: k.avg_risk_score.toFixed(1), foot: "Composite scale 0–100", color: "#38BDF8" },
    { label: "False Positive Rate", val: fmtPct(k.false_positive_rate, 1), foot: `Recall ${fmtPct(k.recall, 0)} · Prec ${fmtPct(k.precision, 0)}`, color: "#10B981" },
  ];

  document.getElementById("dashboard-kpis").innerHTML = kpis.map((item) => `
    <div class="kpi-card" style="--accent-line:${escapeHtml(item.color)}">
      <div class="kpi-label">${escapeHtml(item.label)}</div>
      <div class="kpi-value">${escapeHtml(item.val)}</div>
      <div class="kpi-foot">${escapeHtml(item.foot)}</div>
    </div>
  `).join("");

  renderHourlyChart(data.hourly_series || []);
  renderScatterChart(data.scatter_points || []);
  renderTierBars(data.tier_counts || {}, k.total_transactions || 1);
  renderTopAlerts(data.top_alerts || []);
  renderMccBreakdown(data.mcc_breakdown || []);
  renderAuditTrail(data.audit_logs || []);
}

function renderHourlyChart(series) {
  const W = 560, H = 220, padL = 32, padR = 12, padT = 16, padB = 28;
  const maxVal = Math.max(2, ...series.map((s) => s.legit + s.fraud));
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const barW = innerW / series.length - 3;

  let grid = "";
  for (let i = 0; i <= 4; i++) {
    const y = padT + (innerH * i) / 4;
    const val = Math.round(maxVal * (1 - i / 4));
    grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(148,163,184,0.12)" />`;
    grid += `<text x="${padL - 7}" y="${y + 4}" text-anchor="end" fill="#8FA1B8" font-size="10" font-family="ui-monospace,monospace">${val}</text>`;
  }

  let bars = "";
  series.forEach((s, i) => {
    const x = padL + i * (innerW / series.length) + 1.5;
    const legitH = (s.legit / maxVal) * innerH;
    const fraudH = (s.fraud / maxVal) * innerH;
    const yLegit = padT + innerH - legitH;
    const yFraud = yLegit - fraudH;
    const title = `${s.label}:00 · Legit: ${s.legit}, Fraud: ${s.fraud}`;
    bars += `<g><title>${escapeHtml(title)}</title>`;
    if (s.legit > 0) bars += `<rect x="${x.toFixed(1)}" y="${yLegit.toFixed(1)}" width="${barW.toFixed(1)}" height="${legitH.toFixed(1)}" rx="2" fill="#10B981" opacity="0.88" />`;
    if (s.fraud > 0) bars += `<rect x="${x.toFixed(1)}" y="${yFraud.toFixed(1)}" width="${barW.toFixed(1)}" height="${fraudH.toFixed(1)}" rx="2" fill="#F43F5E" />`;
    if (i % 3 === 0) {
      bars += `<text x="${(x + barW / 2).toFixed(1)}" y="${H - 9}" text-anchor="middle" fill="#8FA1B8" font-size="10" font-family="ui-monospace,monospace">${s.label}</text>`;
    }
    bars += `</g>`;
  });

  document.getElementById("chart-hourly").innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Hourly transaction bar chart">
      ${grid}${bars}
      <line x1="${padL}" y1="${padT + innerH}" x2="${W - padR}" y2="${padT + innerH}" stroke="#233045" />
    </svg>`;
}

function renderScatterChart(points) {
  const W = 560, H = 220, padL = 44, padR = 16, padT = 16, padB = 30;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const minLog = Math.log10(40);
  const maxLog = Math.log10(600000);

  let grid = "";
  [0, 25, 50, 75, 100].forEach((score) => {
    const y = padT + innerH * (1 - score / 100);
    const stroke = score === 55 ? "rgba(245,158,11,0.5)" : "rgba(148,163,184,0.12)";
    grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="${stroke}" />`;
    grid += `<text x="${padL - 7}" y="${y + 4}" text-anchor="end" fill="#8FA1B8" font-size="10" font-family="ui-monospace,monospace">${score}</text>`;
  });
  // Decision lines
  const y55 = padT + innerH * (1 - 55 / 100);
  grid += `<line x1="${padL}" y1="${y55}" x2="${W - padR}" y2="${y55}" stroke="#F59E0B" stroke-dasharray="4 4" stroke-width="1" opacity="0.7" />`;
  grid += `<text x="${W - padR - 4}" y="${y55 - 4}" text-anchor="end" fill="#F59E0B" font-size="9.5" font-family="ui-monospace,monospace">Review Cutoff 55</text>`;

  [100, 1000, 10000, 100000, 500000].forEach((amt) => {
    const ratio = (Math.log10(amt) - minLog) / (maxLog - minLog);
    const x = padL + Math.max(0, Math.min(1, ratio)) * innerW;
    const lbl = amt >= 1000 ? `₹${amt / 1000}k` : `₹${amt}`;
    grid += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${padT + innerH}" stroke="rgba(148,163,184,0.08)" />`;
    grid += `<text x="${x}" y="${H - 10}" text-anchor="middle" fill="#8FA1B8" font-size="10" font-family="ui-monospace,monospace">${lbl}</text>`;
  });

  const dots = points.map((p) => {
    const logVal = Math.log10(Math.max(40, Math.min(600000, p.amount)));
    const x = padL + ((logVal - minLog) / (maxLog - minLog)) * innerW;
    const y = padT + innerH * (1 - Math.max(0, Math.min(100, p.risk_score)) / 100);
    const color = p.is_fraud_label === 1 ? "#F43F5E" : "#38BDF8";
    const tip = `${p.id} · ${p.customer_name} · ${fmtINR(p.amount)} · Score ${p.risk_score.toFixed(0)} (${p.risk_tier})`;
    return `<circle class="scatter-dot" data-txid="${escapeHtml(p.id)}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${p.is_fraud_label === 1 ? 6 : 5}" fill="${color}" opacity="0.86" stroke="#0B1018" stroke-width="1"><title>${escapeHtml(tip)}</title></circle>`;
  }).join("");

  const container = document.getElementById("chart-scatter");
  container.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Risk score vs amount scatter plot">${grid}${dots}</svg>`;
  container.querySelectorAll(".scatter-dot").forEach((dot) => {
    dot.addEventListener("click", () => openTxModal(dot.dataset.txid));
  });
}

function renderTierBars(counts, total) {
  const rows = [
    ["APPROVE", "Auto-Approve (0–29)", "#10B981"],
    ["STEP_UP_OTP", "Step-Up OTP (30–54)", "#38BDF8"],
    ["MANUAL_REVIEW", "Manual Review (55–74)", "#F59E0B"],
    ["BLOCK", "Hard Block (75–100)", "#F43F5E"],
  ];
  document.getElementById("chart-tiers").innerHTML = rows.map(([key, label, color]) => {
    const c = Number(counts[key] || 0);
    const pct = total > 0 ? (c / total) * 100 : 0;
    return `
      <div class="tier-bar-row">
        <div class="tier-bar-head"><span>${escapeHtml(label)}</span><span class="mono">${c} (${pct.toFixed(0)}%)</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${pct.toFixed(1)}%;background:${color}"></div></div>
      </div>`;
  }).join("");
}

function renderTopAlerts(alerts) {
  const body = document.getElementById("dashboard-alerts-body");
  body.innerHTML = alerts.map((t) => {
    const topReason = (t.reason_codes && t.reason_codes[0])
      ? `+${t.reason_codes[0].points} ${t.reason_codes[0].signal}`
      : "Clean baseline";
    return `
      <tr>
        <td><button class="tx-link" data-inspect="${escapeHtml(t.id)}">${escapeHtml(t.id)}</button></td>
        <td>${escapeHtml(t.customer_name || t.customer_id)}</td>
        <td><div class="cell-trunc">${escapeHtml(t.merchant)}</div><div class="cell-sub">${escapeHtml(t.city)}, ${escapeHtml(t.country)}</div></td>
        <td class="num">${fmtINR(t.amount)}</td>
        <td class="num" style="color:${tierColor(t.risk_tier)};font-weight:700">${Number(t.risk_score).toFixed(0)}</td>
        <td><span class="tier-badge tier-${escapeHtml(t.risk_tier)}">${escapeHtml(t.risk_tier)}</span></td>
        <td class="cell-sub cell-trunc">${escapeHtml(topReason)}</td>
      </tr>`;
  }).join("");
  body.querySelectorAll("[data-inspect]").forEach((btn) => {
    btn.addEventListener("click", () => openTxModal(btn.dataset.inspect));
  });
}

function renderMccBreakdown(items) {
  document.getElementById("chart-mcc").innerHTML = items.map((m) => {
    const info = state.presets.mcc_catalog[m.mcc];
    const label = info ? info.label : m.mcc;
    const color = m.avg_score >= 65 ? "#F43F5E" : m.avg_score >= 35 ? "#F59E0B" : "#10B981";
    return `
      <div class="mcc-row">
        <span class="mcc-name" title="${escapeHtml(label)}">${escapeHtml(label)}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, m.avg_score).toFixed(1)}%;background:${color}"></div></div>
        <span class="num" style="color:${color}">${m.avg_score.toFixed(0)} pts</span>
        <span class="num muted">${m.fraud}/${m.count} fraud</span>
      </div>`;
  }).join("");
}

function renderAuditTrail(logs) {
  document.getElementById("audit-trail").innerHTML = logs.map((l) => {
    const cls = /BLOCK|DELETED/.test(l.action) ? "block" : /APPROVE/.test(l.action) ? "approve" : /ESCALAT|REVIEW/.test(l.action) ? "warn" : "";
    return `
      <div class="audit-item">
        <span class="audit-tag ${cls}">${escapeHtml(l.action)}</span>
        <div>
          <div><strong>${escapeHtml(l.entity_id)}</strong> — ${escapeHtml(l.details)}</div>
          <div class="cell-sub mono">${escapeHtml(fmtTs(l.created_at))}</div>
        </div>
      </div>`;
  }).join("");
}

/* ---------- TAB 2: Live Simulator ---------- */
function initSimulator() {
  const custSel = document.getElementById("sim-customer");
  custSel.innerHTML = state.customers.map((c) =>
    `<option value="${escapeHtml(c.id)}">${escapeHtml(c.full_name)} (${escapeHtml(c.home_city)} · Med ${fmtINR(c.median_amount)})</option>`
  ).join("");

  const mccSel = document.getElementById("sim-mcc");
  mccSel.innerHTML = Object.entries(state.presets.mcc_catalog).map(([key, info]) =>
    `<option value="${escapeHtml(key)}">${escapeHtml(info.code)} — ${escapeHtml(info.label)} (+${info.risk_points} pts)</option>`
  ).join("");

  const locSel = document.getElementById("sim-loc-preset");
  locSel.innerHTML = state.presets.locations.map((loc, idx) =>
    `<option value="${idx}">${escapeHtml(loc.city)}, ${escapeHtml(loc.country)} (${loc.lat.toFixed(2)}, ${loc.lon.toFixed(2)})</option>`
  ).join("");
  locSel.addEventListener("change", () => {
    const loc = state.presets.locations[Number(locSel.value)];
    if (!loc) return;
    document.getElementById("sim-city").value = loc.city;
    document.getElementById("sim-country").value = loc.country;
    document.getElementById("sim-lat").value = loc.lat.toFixed(4);
    document.getElementById("sim-lon").value = loc.lon.toFixed(4);
    document.getElementById("sim-ip-country").value = loc.country;
  });

  const scWrap = document.getElementById("scenario-buttons");
  scWrap.innerHTML = state.presets.scenarios.map((sc) => `
    <button type="button" class="scenario-btn" data-sc="${escapeHtml(sc.id)}">
      <div class="scenario-head">
        <span class="scenario-title">${escapeHtml(sc.label)}</span>
        <span class="sc-tag sc-${escapeHtml(sc.badge)}">${escapeHtml(sc.badge)}</span>
      </div>
      <div class="scenario-desc">${escapeHtml(sc.description)}</div>
    </button>
  `).join("");
  scWrap.querySelectorAll(".scenario-btn").forEach((btn) => {
    btn.addEventListener("click", () => applyScenario(btn.dataset.sc));
  });

  document.getElementById("btn-preview-score").addEventListener("click", previewScore);
  document.getElementById("sim-form").addEventListener("submit", commitTransaction);
}

function applyScenario(scenarioId) {
  const sc = state.presets.scenarios.find((s) => s.id === scenarioId);
  if (!sc) return;
  document.getElementById("sim-customer").value = sc.customer_id;
  document.getElementById("sim-amount").value = sc.amount;
  document.getElementById("sim-merchant").value = sc.merchant;
  document.getElementById("sim-mcc").value = sc.mcc;
  document.getElementById("sim-channel").value = sc.channel;
  document.getElementById("sim-city").value = sc.city;
  document.getElementById("sim-country").value = sc.country;
  document.getElementById("sim-ip-country").value = sc.ip_country;
  document.getElementById("sim-lat").value = sc.lat;
  document.getElementById("sim-lon").value = sc.lon;
  document.getElementById("sim-device-id").value = sc.device_id;
  document.getElementById("sim-offset-min").value = sc.offset_minutes;
  document.getElementById("sim-local-hour").value = sc.local_hour;
  document.getElementById("sim-new-device").checked = !!sc.is_new_device;
  document.getElementById("sim-vpn").checked = !!sc.is_vpn_proxy;
  document.getElementById("sim-label-fraud").checked = !!sc.expected_label;
  document.getElementById("sim-feedback").textContent = "";
  previewScore();
}

function collectSimPayload() {
  return {
    customer_id: document.getElementById("sim-customer").value,
    amount: Number(document.getElementById("sim-amount").value),
    merchant: document.getElementById("sim-merchant").value.trim(),
    mcc: document.getElementById("sim-mcc").value,
    channel: document.getElementById("sim-channel").value,
    city: document.getElementById("sim-city").value.trim(),
    country: document.getElementById("sim-country").value.trim().toUpperCase(),
    ip_country: document.getElementById("sim-ip-country").value.trim().toUpperCase(),
    lat: Number(document.getElementById("sim-lat").value),
    lon: Number(document.getElementById("sim-lon").value),
    device_id: document.getElementById("sim-device-id").value.trim(),
    offset_minutes: Number(document.getElementById("sim-offset-min").value),
    local_hour: Number(document.getElementById("sim-local-hour").value),
    is_new_device: document.getElementById("sim-new-device").checked,
    is_vpn_proxy: document.getElementById("sim-vpn").checked,
    is_fraud_label: document.getElementById("sim-label-fraud").checked ? 1 : 0,
  };
}

async function previewScore() {
  try {
    const result = await apiJson("/api/score", { method: "POST", body: JSON.stringify(collectSimPayload()) });
    renderSimVerdict(result);
  } catch (err) {
    document.getElementById("sim-feedback").innerHTML = `<span class="accent-rose">${escapeHtml(err.message)}</span>`;
  }
}

async function commitTransaction(e) {
  e.preventDefault();
  const fb = document.getElementById("sim-feedback");
  try {
    const resp = await apiJson("/api/transactions", { method: "POST", body: JSON.stringify(collectSimPayload()) });
    const tx = resp.transaction;
    fb.innerHTML = `<span class="accent-emerald">Saved <strong>${escapeHtml(tx.id)}</strong> · Score ${Number(tx.risk_score).toFixed(0)}/100 (${escapeHtml(tx.risk_tier)}) — ${escapeHtml(tx.review_status)}.</span>`;
    showToast(`Transaction ${tx.id} persisted (${tx.risk_tier})`);
    await Promise.all([loadDashboard(), loadQueue()]);
    // Also re-render verdict from persisted record
    renderSimVerdict({
      risk_score: tx.risk_score,
      raw_score: tx.raw_score,
      fraud_probability: tx.fraud_probability,
      risk_tier: tx.risk_tier,
      reason_codes: tx.reason_codes,
      telemetry: {
        z_score: tx.z_score,
        distance_from_prev_km: tx.distance_from_prev_km,
        delta_minutes: tx.delta_minutes,
        travel_speed_kmh: tx.travel_speed_kmh,
        is_impossible_travel: tx.is_impossible_travel,
        velocity_1h_count: tx.velocity_1h_count,
        velocity_1h_amount: tx.velocity_1h_amount,
      },
    });
  } catch (err) {
    fb.innerHTML = `<span class="accent-rose">${escapeHtml(err.message)}</span>`;
    showToast(err.message, true);
  }
}

function renderGaugeSvg(score, tier) {
  const color = tierColor(tier);
  const r = 64, cx = 86, cy = 88;
  const circ = Math.PI * r;
  const pct = Math.max(0, Math.min(100, Number(score) || 0)) / 100;
  const dash = (circ * pct).toFixed(1);
  return `
    <svg viewBox="0 0 172 118" width="172" height="118" aria-label="Risk score gauge">
      <path d="M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}" fill="none" stroke="#1E293B" stroke-width="14" stroke-linecap="round"/>
      <path d="M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}" fill="none" stroke="${color}" stroke-width="14" stroke-linecap="round"
            stroke-dasharray="${dash} ${circ.toFixed(1)}"/>
      <text x="${cx}" y="${cy - 14}" text-anchor="middle" fill="#F1F5F9" font-size="30" font-weight="800" font-family="ui-monospace,monospace">${Math.round(score)}</text>
      <text x="${cx}" y="${cy + 5}" text-anchor="middle" fill="${color}" font-size="10.5" font-weight="700" font-family="ui-monospace,monospace">OUT OF 100</text>
      <text x="${cx}" y="${cy + 22}" text-anchor="middle" fill="#8FA1B8" font-size="10" font-family="ui-monospace,monospace">${escapeHtml(tier)}</text>
    </svg>`;
}

function renderSimVerdict(result) {
  const pill = document.getElementById("sim-tier-pill");
  pill.className = `tier-badge tier-${result.risk_tier}`;
  pill.textContent = result.risk_tier;
  document.getElementById("sim-gauge").innerHTML = renderGaugeSvg(result.risk_score, result.risk_tier);

  const t = result.telemetry || {};
  const speedColor = t.is_impossible_travel ? "accent-rose" : (t.travel_speed_kmh >= 500 ? "accent-amber" : "accent-emerald");
  const zColor = t.z_score >= 3.5 ? "accent-rose" : (t.z_score >= 2.2 ? "accent-amber" : "accent-emerald");

  document.getElementById("sim-telemetry").innerHTML = `
    <div class="tele-box">
      <div class="tele-label">Travel Velocity</div>
      <div class="tele-val ${speedColor}">${Number(t.travel_speed_kmh || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })} km/h</div>
      <div class="tele-sub">${Number(t.distance_from_prev_km || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })} km / ${t.delta_minutes != null ? t.delta_minutes + " min" : "first tx"}</div>
    </div>
    <div class="tele-box">
      <div class="tele-label">MAD Z-Score</div>
      <div class="tele-val ${zColor}">${Number(t.z_score || 0).toFixed(2)}σ</div>
      <div class="tele-sub">Prob: ${fmtPct(result.fraud_probability, 1)}</div>
    </div>
    <div class="tele-box">
      <div class="tele-label">1h Velocity Burst</div>
      <div class="tele-val">${Number(t.velocity_1h_count || 1)} txns</div>
      <div class="tele-sub">${fmtINR(t.velocity_1h_amount || 0)} rolling</div>
    </div>
    <div class="tele-box">
      <div class="tele-label">Raw Ensemble Sum</div>
      <div class="tele-val">${Number(result.raw_score || result.risk_score)} pts</div>
      <div class="tele-sub">${result.raw_score > 100 ? "Clamped to 100 cap" : "Within 0–100 scale"}</div>
    </div>
  `;

  const reasons = result.reason_codes || [];
  const listEl = document.getElementById("sim-reasons");
  if (!reasons.length) {
    listEl.innerHTML = `<div class="tele-box accent-emerald">No elevated fraud signals detected. Baseline behavior matches customer profile.</div>`;
    return;
  }
  const maxPts = Math.max(30, ...reasons.map((r) => r.points));
  listEl.innerHTML = reasons.map((r) => {
    const barColor = r.severity === "CRITICAL" ? "#F43F5E" : r.severity === "HIGH" ? "#F59E0B" : r.severity === "MEDIUM" ? "#38BDF8" : "#10B981";
    return `
      <div class="reason-item ${escapeHtml(r.severity)}">
        <div class="reason-top">
          <span class="reason-name">${escapeHtml(r.signal)}</span>
          <span class="reason-pts" style="color:${barColor}">+${Number(r.points)} pts</span>
        </div>
        <div class="reason-detail">${escapeHtml(r.detail)}</div>
        <div class="reason-bar"><div style="width:${((r.points / maxPts) * 100).toFixed(0)}%;background:${barColor}"></div></div>
      </div>`;
  }).join("");
}

/* ---------- TAB 3: Investigation Queue ---------- */
function initQueueControls() {
  let timer;
  document.getElementById("q-search").addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(loadQueue, 180);
  });
  ["q-tier", "q-status", "q-label"].forEach((id) => {
    document.getElementById(id).addEventListener("change", loadQueue);
  });
}

async function loadQueue() {
  const params = new URLSearchParams({
    q: document.getElementById("q-search").value.trim(),
    tier: document.getElementById("q-tier").value,
    status: document.getElementById("q-status").value,
    label: document.getElementById("q-label").value,
  });
  const data = await apiJson(`/api/transactions?${params.toString()}`);
  state.queueTxns = data.transactions || [];
  document.getElementById("q-count").textContent = `${data.count} txns`;

  const body = document.getElementById("queue-body");
  if (!state.queueTxns.length) {
    body.innerHTML = `<tr><td colspan="12" class="muted" style="text-align:center;padding:24px">No transactions match the active filters.</td></tr>`;
    return;
  }

  body.innerHTML = state.queueTxns.map((t) => `
    <tr>
      <td><button class="tx-link" data-open="${escapeHtml(t.id)}">${escapeHtml(t.id)}</button></td>
      <td class="mono cell-sub">${escapeHtml(fmtTs(t.timestamp).slice(5, 16))}</td>
      <td>${escapeHtml(t.customer_name || t.customer_id)}</td>
      <td><div class="cell-trunc">${escapeHtml(t.merchant)}</div><div class="cell-sub">${escapeHtml(t.city)}, ${escapeHtml(t.country)}${t.is_vpn_proxy ? " · VPN" : ""}</div></td>
      <td class="num">${fmtINR(t.amount)}</td>
      <td class="num ${t.is_impossible_travel ? "accent-rose" : ""}">${t.travel_speed_kmh > 0 ? Math.round(t.travel_speed_kmh).toLocaleString("en-IN") + " km/h" : "—"}</td>
      <td class="num ${t.z_score >= 3.5 ? "accent-rose" : ""}">${Number(t.z_score).toFixed(1)}σ</td>
      <td class="num" style="color:${tierColor(t.risk_tier)};font-weight:700">${Number(t.risk_score).toFixed(0)}</td>
      <td><span class="tier-badge tier-${escapeHtml(t.risk_tier)}">${escapeHtml(t.risk_tier)}</span></td>
      <td><span class="status-badge status-${escapeHtml(t.review_status)}">${escapeHtml(t.review_status)}</span></td>
      <td><span class="label-badge ${t.is_fraud_label === 1 ? "label-fraud" : "label-legit"}">${t.is_fraud_label === 1 ? "FRAUD" : "LEGIT"}</span></td>
      <td><button class="btn btn-secondary btn-sm" data-open="${escapeHtml(t.id)}">Inspect</button></td>
    </tr>
  `).join("");

  body.querySelectorAll("[data-open]").forEach((btn) => {
    btn.addEventListener("click", () => openTxModal(btn.dataset.open));
  });
}

/* ---------- TAB 4: Model Threshold & ROC/AUC Lab ---------- */
function initLabControls() {
  const thEl = document.getElementById("lab-threshold");
  const frEl = document.getElementById("lab-friction");
  let debTimer;
  const trigger = () => {
    document.getElementById("lab-threshold-val").textContent = thEl.value;
    document.getElementById("lab-friction-val").textContent = fmtINR(frEl.value);
    clearTimeout(debTimer);
    debTimer = setTimeout(loadEvaluation, 60);
  };
  thEl.addEventListener("input", trigger);
  frEl.addEventListener("input", trigger);

  document.getElementById("btn-optimal-f1").addEventListener("click", () => {
    if (!state.lastEval) return;
    thEl.value = state.lastEval.financial.optimal_f1_threshold;
    trigger();
  });
  document.getElementById("btn-optimal-net").addEventListener("click", () => {
    if (!state.lastEval) return;
    thEl.value = state.lastEval.financial.optimal_net_threshold;
    trigger();
  });
}

async function loadEvaluation() {
  const threshold = Number(document.getElementById("lab-threshold").value || 55);
  const friction = Number(document.getElementById("lab-friction").value || 350);
  const data = await apiJson(`/api/evaluate?threshold=${encodeURIComponent(threshold)}&friction=${encodeURIComponent(friction)}`);
  state.lastEval = data;
  const m = data.metrics;
  const cm = data.confusion_matrix;
  const fin = data.financial;

  document.getElementById("lab-auc-badge").textContent = `ROC-AUC ${m.auc.toFixed(4)} · PR-AUC ${m.pr_auc.toFixed(3)}`;

  const cards = [
    { label: "Precision", val: fmtPct(m.precision, 1), foot: `${cm.tp} / ${cm.tp + cm.fp} flagged truly fraud`, color: "#38BDF8" },
    { label: "Recall (TPR)", val: fmtPct(m.recall, 1), foot: `${cm.tp} / ${data.positives} fraud caught`, color: "#10B981" },
    { label: "F1 Score", val: m.f1.toFixed(3), foot: `Optimal F1 ${fin.optimal_f1.toFixed(3)} @ ${fin.optimal_f1_threshold}`, color: "#10B981" },
    { label: "Accuracy", val: fmtPct(m.accuracy, 1), foot: `${cm.tp + cm.tn} / ${data.sample_size} correct`, color: "#38BDF8" },
    { label: "False Positive Rate", val: fmtPct(m.fpr, 1), foot: `${cm.fp} / ${data.negatives} legit declined`, color: "#F59E0B" },
    { label: "Exact ROC-AUC", val: m.auc.toFixed(4), foot: "Trapezoidal integration", color: "#F43F5E" },
  ];
  document.getElementById("lab-metrics").innerHTML = cards.map((c) => `
    <div class="kpi-card" style="--accent-line:${c.color}">
      <div class="kpi-label">${escapeHtml(c.label)}</div>
      <div class="kpi-value">${escapeHtml(c.val)}</div>
      <div class="kpi-foot">${escapeHtml(c.foot)}</div>
    </div>
  `).join("");

  renderRocSvg(data.roc_curve || [], m.fpr, m.tpr, m.auc, threshold);
  renderHistogramSvg(data.histogram || [], threshold);

  document.getElementById("confusion-matrix").innerHTML = `
    <div></div>
    <div class="cm-axis">Predicted: Fraud (≥ ${threshold})</div>
    <div class="cm-axis">Predicted: Legit (&lt; ${threshold})</div>
    <div class="cm-axis">Actual:<br/>Fraud (${data.positives})</div>
    <div class="cm-cell cm-tp"><div class="cm-tag accent-emerald">TRUE POSITIVE</div><div class="cm-val">${cm.tp}</div><div class="cm-desc">Fraud Caught &amp; Blocked</div></div>
    <div class="cm-cell cm-fn"><div class="cm-tag accent-rose">FALSE NEGATIVE</div><div class="cm-val">${cm.fn}</div><div class="cm-desc">Fraud Missed (Leakage)</div></div>
    <div class="cm-axis">Actual:<br/>Legit (${data.negatives})</div>
    <div class="cm-cell cm-fp"><div class="cm-tag accent-amber">FALSE POSITIVE</div><div class="cm-val">${cm.fp}</div><div class="cm-desc">Legit Declined (Friction)</div></div>
    <div class="cm-cell cm-tn"><div class="cm-tag accent-sky">TRUE NEGATIVE</div><div class="cm-val">${cm.tn}</div><div class="cm-desc">Clean Approval</div></div>
  `;

  document.getElementById("financial-impact").innerHTML = `
    <div class="econ-row"><span class="econ-label">Fraud Prevented (Sum of TP Amounts)</span><span class="econ-val accent-emerald">+${fmtINR(fin.fraud_prevented_inr)}</span></div>
    <div class="econ-row"><span class="econ-label">Customer Friction Cost (${cm.fp} FP × ${fmtINR(fin.avg_fp_friction_inr)})</span><span class="econ-val accent-amber">-${fmtINR(fin.friction_cost_inr)}</span></div>
    <div class="econ-row"><span class="econ-label">Fraud Missed / Chargeback Leakage (FN)</span><span class="econ-val accent-rose">${fmtINR(fin.fraud_missed_inr)}</span></div>
    <div class="econ-row net"><span class="econ-label"><strong>Net Savings vs. No-Detection Baseline</strong></span><span class="econ-val ${fin.net_savings_inr >= 0 ? "accent-emerald" : "accent-rose"}">${fmtINR(fin.net_savings_inr)}</span></div>
  `;
}

function renderRocSvg(curve, curFpr, curTpr, auc, threshold) {
  const W = 500, H = 260, padL = 46, padR = 20, padT = 18, padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const px = (x) => padL + x * innerW;
  const py = (y) => padT + (1 - y) * innerH;

  let grid = "";
  [0, 0.25, 0.5, 0.75, 1.0].forEach((v) => {
    grid += `<line x1="${padL}" y1="${py(v)}" x2="${W - padR}" y2="${py(v)}" stroke="rgba(148,163,184,0.12)"/>`;
    grid += `<line x1="${px(v)}" y1="${padT}" x2="${px(v)}" y2="${padT + innerH}" stroke="rgba(148,163,184,0.12)"/>`;
    grid += `<text x="${padL - 7}" y="${py(v) + 4}" text-anchor="end" fill="#8FA1B8" font-size="10" font-family="ui-monospace,monospace">${v.toFixed(2)}</text>`;
    grid += `<text x="${px(v)}" y="${H - 15}" text-anchor="middle" fill="#8FA1B8" font-size="10" font-family="ui-monospace,monospace">${v.toFixed(2)}</text>`;
  });

  const pathPts = curve.map((p) => `${px(p.fpr).toFixed(1)},${py(p.tpr).toFixed(1)}`).join(" ");
  const areaPts = `${px(0)},${py(0)} ${pathPts} ${px(1)},${py(0)}`;
  const cx = px(curFpr), cy = py(curTpr);

  document.getElementById("chart-roc").innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="ROC curve with AUC ${auc}">
      <defs>
        <linearGradient id="rocFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#10B981" stop-opacity="0.34"/>
          <stop offset="100%" stop-color="#10B981" stop-opacity="0.02"/>
        </linearGradient>
      </defs>
      ${grid}
      <line x1="${px(0)}" y1="${py(0)}" x2="${px(1)}" y2="${py(1)}" stroke="#64748B" stroke-dasharray="5 5" stroke-width="1.3"/>
      <polygon points="${areaPts}" fill="url(#rocFill)"/>
      <polyline points="${pathPts}" fill="none" stroke="#10B981" stroke-width="2.6" stroke-linejoin="round"/>
      <line x1="${cx}" y1="${padT}" x2="${cx}" y2="${padT + innerH}" stroke="#F59E0B" stroke-dasharray="3 3" stroke-width="1"/>
      <line x1="${padL}" y1="${cy}" x2="${W - padR}" y2="${cy}" stroke="#F59E0B" stroke-dasharray="3 3" stroke-width="1"/>
      <circle cx="${cx}" cy="${cy}" r="6.5" fill="#F59E0B" stroke="#0B1018" stroke-width="2">
        <title>Threshold ${threshold}: FPR ${curFpr.toFixed(3)}, TPR ${curTpr.toFixed(3)}</title>
      </circle>
      <text x="${Math.min(W - 110, cx + 10)}" y="${Math.max(padT + 14, cy - 8)}" fill="#F59E0B" font-size="10.5" font-weight="700" font-family="ui-monospace,monospace">T=${threshold} (${curFpr.toFixed(2)}, ${curTpr.toFixed(2)})</text>
      <text x="${W / 2}" y="${H - 2}" text-anchor="middle" fill="#8FA1B8" font-size="10">False Positive Rate (1 - Specificity)</text>
      <text x="12" y="${H / 2}" text-anchor="middle" fill="#8FA1B8" font-size="10" transform="rotate(-90 12 ${H / 2})">True Positive Rate (Recall)</text>
    </svg>`;
}

function renderHistogramSvg(bins, threshold) {
  const W = 500, H = 260, padL = 34, padR = 16, padT = 20, padB = 34;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxVal = Math.max(2, ...bins.map((b) => Math.max(b.legit, b.fraud)));
  const slotW = innerW / bins.length;

  let grid = "";
  for (let i = 0; i <= 4; i++) {
    const y = padT + (innerH * i) / 4;
    grid += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="rgba(148,163,184,0.12)"/>`;
    grid += `<text x="${padL - 7}" y="${y + 4}" text-anchor="end" fill="#8FA1B8" font-size="10" font-family="ui-monospace,monospace">${Math.round(maxVal * (1 - i / 4))}</text>`;
  }

  let bars = "";
  bins.forEach((b, i) => {
    const x0 = padL + i * slotW + 3;
    const bw = (slotW - 8) / 2;
    const lh = (b.legit / maxVal) * innerH;
    const fh = (b.fraud / maxVal) * innerH;
    bars += `<rect x="${x0}" y="${padT + innerH - lh}" width="${bw}" height="${lh}" rx="2" fill="#10B981" opacity="0.85"><title>Score ${b.bin}: ${b.legit} legit</title></rect>`;
    bars += `<rect x="${x0 + bw + 2}" y="${padT + innerH - fh}" width="${bw}" height="${fh}" rx="2" fill="#F43F5E" opacity="0.92"><title>Score ${b.bin}: ${b.fraud} fraud</title></rect>`;
    bars += `<text x="${x0 + bw + 1}" y="${H - 14}" text-anchor="middle" fill="#8FA1B8" font-size="9.5" font-family="ui-monospace,monospace">${b.bin}</text>`;
  });

  const tx = padL + (threshold / 100) * innerW;
  const line = `
    <line x1="${tx}" y1="${padT}" x2="${tx}" y2="${padT + innerH}" stroke="#F59E0B" stroke-width="2" stroke-dasharray="4 3"/>
    <text x="${Math.min(W - 60, Math.max(padL + 30, tx))}" y="${padT - 5}" text-anchor="middle" fill="#F59E0B" font-size="10" font-weight="700" font-family="ui-monospace,monospace">Cutoff ${threshold}</text>`;

  document.getElementById("chart-histogram").innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Score distribution histogram">
      ${grid}${bars}${line}
      <line x1="${padL}" y1="${padT + innerH}" x2="${W - padR}" y2="${padT + innerH}" stroke="#233045"/>
      <text x="${W / 2}" y="${H - 2}" text-anchor="middle" fill="#8FA1B8" font-size="10">Composite Ensemble Risk Score Bucket (0–100)</text>
    </svg>`;
}

/* ---------- TAB 5: Customer Profiles ---------- */
async function loadCustomers() {
  const data = await apiJson("/api/customers");
  state.customers = data.customers || [];
  document.getElementById("customer-grid").innerHTML = state.customers.map((c) => {
    const s = c.stats || {};
    return `
      <div class="cust-card">
        <div class="cust-head">
          <div>
            <div class="cust-name">${escapeHtml(c.full_name)}</div>
            <div class="cust-id">${escapeHtml(c.id)} · ${escapeHtml(c.home_city)}, ${escapeHtml(c.home_country)}</div>
          </div>
          <span class="cust-tier">${escapeHtml(c.account_tier)}</span>
        </div>
        <div class="cust-stats">
          <div class="cust-stat"><span>Median Spend</span><strong>${fmtINR(c.median_amount)}</strong></div>
          <div class="cust-stat"><span>MAD Dispersion</span><strong>${fmtINR(c.mad_amount)}</strong></div>
          <div class="cust-stat"><span>Txns / Fraud</span><strong>${s.tx_count || 0} / <em style="font-style:normal;color:${(s.fraud_count || 0) > 0 ? "#F43F5E" : "#10B981"}">${s.fraud_count || 0}</em></strong></div>
          <div class="cust-stat"><span>Avg Risk Score</span><strong>${Number(s.avg_risk || 0).toFixed(1)}</strong></div>
        </div>
        <div class="cust-meta">Active Window: <span class="mono">${String(c.active_hour_start).padStart(2, "0")}:00–${String(c.active_hour_end).padStart(2, "0")}:00</span> · Last seen: <strong>${escapeHtml(s.last_city || c.home_city)}</strong></div>
        <div class="device-chips">${(c.known_devices || []).map((d) => `<span class="chip">${escapeHtml(d)}</span>`).join("")}</div>
        <button class="btn btn-secondary btn-sm" data-sim-cust="${escapeHtml(c.id)}">⚡ Simulate Transaction</button>
      </div>`;
  }).join("");

  document.querySelectorAll("[data-sim-cust]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("sim-customer").value = btn.dataset.simCust;
      switchTab("simulator");
      previewScore();
    });
  });
}

/* ---------- Modal Inspection & Review ---------- */
function initModal() {
  const close = () => {
    document.getElementById("tx-modal").classList.add("hidden");
    state.currentTx = null;
  };
  document.getElementById("modal-close").addEventListener("click", close);
  document.getElementById("modal-close-bg").addEventListener("click", close);
  document.getElementById("btn-approve-tx").addEventListener("click", () => submitReview("APPROVE"));
  document.getElementById("btn-block-tx").addEventListener("click", () => submitReview("BLOCK"));
  document.getElementById("btn-escalate-tx").addEventListener("click", () => submitReview("ESCALATE"));
  document.getElementById("btn-delete-tx").addEventListener("click", deleteCurrentTx);
}

async function openTxModal(txId) {
  try {
    const data = await apiJson(`/api/transactions/${encodeURIComponent(txId)}`);
    const tx = data.transaction;
    state.currentTx = tx;
    document.getElementById("modal-title").textContent = `${tx.id} — ${fmtINR(tx.amount)} · ${tx.risk_tier}`;
    document.getElementById("modal-subtitle").textContent = `${tx.customer_name} (${tx.customer_id}) · ${tx.merchant} · ${fmtTs(tx.timestamp)}`;
    document.getElementById("review-notes").value = tx.reviewer_notes || "";

    const reasonsHtml = (tx.reason_codes || []).map((r) => `
      <div class="reason-item ${escapeHtml(r.severity)}">
        <div class="reason-top">
          <span class="reason-name">${escapeHtml(r.signal)}</span>
          <span class="reason-pts">+${Number(r.points)} pts</span>
        </div>
        <div class="reason-detail">${escapeHtml(r.detail)}</div>
      </div>`).join("") || `<div class="tele-box accent-emerald">No elevated risk signals triggered.</div>`;

    document.getElementById("modal-body").innerHTML = `
      <div class="detail-grid">
        <div class="tele-box"><div class="tele-label">Composite Score</div><div class="tele-val" style="color:${tierColor(tx.risk_tier)}">${Number(tx.risk_score).toFixed(0)} / 100</div><div class="tele-sub">Prob ${fmtPct(tx.fraud_probability, 1)}</div></div>
        <div class="tele-box"><div class="tele-label">Travel Velocity</div><div class="tele-val ${tx.is_impossible_travel ? "accent-rose" : ""}">${Math.round(tx.travel_speed_kmh).toLocaleString("en-IN")} km/h</div><div class="tele-sub">${Math.round(tx.distance_from_prev_km).toLocaleString("en-IN")} km in ${tx.delta_minutes != null ? tx.delta_minutes + "m" : "—"}</div></div>
        <div class="tele-box"><div class="tele-label">MAD Z-Score</div><div class="tele-val">${Number(tx.z_score).toFixed(2)}σ</div><div class="tele-sub">Med ${fmtINR(tx.customer_median_amount || 0)}</div></div>
        <div class="tele-box"><div class="tele-label">Network / Device</div><div class="tele-val">${escapeHtml(tx.ip_country)} → ${escapeHtml(tx.country)}</div><div class="tele-sub">${tx.is_new_device ? "New Device" : "Known"} · ${tx.is_vpn_proxy ? "VPN/Proxy" : "Direct IP"}</div></div>
      </div>
      <div>
        <h4 class="section-mini">XAI Reason Code Breakdown</h4>
        <div class="reason-list">${reasonsHtml}</div>
      </div>
      <div class="tele-box">
        <div class="tele-label">Case Status &amp; Ground Truth</div>
        <div style="margin-top:5px;display:flex;gap:10px;align-items:center;flex-wrap:wrap">
          <span class="status-badge status-${escapeHtml(tx.review_status)}">${escapeHtml(tx.review_status)}</span>
          <span class="label-badge ${tx.is_fraud_label === 1 ? "label-fraud" : "label-legit"}">Label: ${tx.is_fraud_label === 1 ? "FRAUD" : "LEGIT"}</span>
          <span class="cell-sub mono">${escapeHtml(tx.case_id || "No Case")} · Device: ${escapeHtml(tx.device_id)} · Rail: ${escapeHtml(tx.channel)}</span>
        </div>
      </div>
    `;
    document.getElementById("tx-modal").classList.remove("hidden");
  } catch (err) {
    showToast(err.message, true);
  }
}

async function submitReview(action) {
  if (!state.currentTx) return;
  try {
    const notes = document.getElementById("review-notes").value.trim();
    const resp = await apiJson(`/api/transactions/${encodeURIComponent(state.currentTx.id)}/review`, {
      method: "POST",
      body: JSON.stringify({ action, notes }),
    });
    showToast(`${resp.transaction.id} marked ${resp.transaction.review_status}`);
    document.getElementById("tx-modal").classList.add("hidden");
    refreshActiveTab();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function deleteCurrentTx() {
  if (!state.currentTx) return;
  if (!window.confirm(`Permanently delete transaction ${state.currentTx.id}?`)) return;
  try {
    await apiJson(`/api/transactions/${encodeURIComponent(state.currentTx.id)}`, { method: "DELETE" });
    showToast(`Deleted ${state.currentTx.id}`);
    document.getElementById("tx-modal").classList.add("hidden");
    refreshActiveTab();
  } catch (err) {
    showToast(err.message, true);
  }
}

document.addEventListener("DOMContentLoaded", bootstrap);
