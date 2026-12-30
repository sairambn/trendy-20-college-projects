/* NeuroTriage AI — Offline SPA Controller & Inline SVG Chart Engine */

(() => {
  "use strict";

  // -------------------------------------------------------------------------
  // State
  // -------------------------------------------------------------------------
  const state = {
    activeTab: "queue",
    esiFilter: "all",
    statusFilter: "all",
    sort: "priority",
    search: "",
    presets: [],
    comorbidities: [],
    esiMeta: {},
    patients: [],
    selectedPatientId: null,
    predictTimer: null,
    lastPrediction: null,
  };

  // -------------------------------------------------------------------------
  // Safe DOM & Formatting Helpers
  // -------------------------------------------------------------------------
  function esc(value) {
    const s = value === null || value === undefined ? "" : String(value);
    return s
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function $(id) {
    return document.getElementById(id);
  }

  function formatTime(iso) {
    if (!iso) return "—";
    try {
      const d = new Date(iso);
      return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    } catch {
      return iso;
    }
  }

  function formatDateTime(iso) {
    if (!iso) return "—";
    try {
      const d = new Date(iso);
      return d.toLocaleString([], {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return iso;
    }
  }

  function riskColor(pct) {
    if (pct >= 70) return "#DC2626";
    if (pct >= 45) return "#EA580C";
    if (pct >= 20) return "#D97706";
    return "#16A34A";
  }

  function news2Class(score) {
    if (score >= 7) return "news2-high";
    if (score >= 5) return "news2-med";
    if (score >= 3) return "news2-lowmed";
    return "news2-low";
  }

  function toast(message, kind = "info") {
    const stack = $("toastStack");
    const el = document.createElement("div");
    el.className = `toast ${kind === "success" ? "toast-success" : kind === "error" ? "toast-error" : ""}`;
    el.textContent = message;
    stack.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transition = "opacity 0.25s";
      setTimeout(() => el.remove(), 260);
    }, 3400);
  }

  async function api(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const isJson = (res.headers.get("content-type") || "").includes("application/json");
    const data = isJson ? await res.json() : await res.text();
    if (!res.ok) {
      const msg = isJson && data.error ? data.error : `Request failed (${res.status})`;
      throw new Error(msg);
    }
    return data;
  }

  // -------------------------------------------------------------------------
  // SVG Visualization Builders (Zero External Libraries)
  // -------------------------------------------------------------------------
  function buildNews2GaugeSVG(score, color) {
    const max = 20;
    const pct = Math.max(0, Math.min(1, score / max));
    const r = 38;
    const cx = 54;
    const cy = 54;
    const circumference = 2 * Math.PI * r;
    const arcLen = circumference * 0.75; // 270 deg gauge
    const dashOffset = arcLen * (1 - pct);

    return `
      <svg viewBox="0 0 108 96" width="108" height="96" aria-label="NEWS2 Score ${score} of 20">
        <g transform="rotate(135 ${cx} ${cy})">
          <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="#E2E8F0" stroke-width="10"
            stroke-dasharray="${arcLen.toFixed(1)} ${circumference.toFixed(1)}" stroke-linecap="round"/>
          <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${esc(color)}" stroke-width="10"
            stroke-dasharray="${arcLen.toFixed(1)} ${circumference.toFixed(1)}"
            stroke-dashoffset="${dashOffset.toFixed(1)}" stroke-linecap="round"/>
        </g>
        <text x="${cx}" y="${cy + 3}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="24" font-weight="900" fill="#0F172A">${score}</text>
        <text x="${cx}" y="${cy + 19}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#64748B" letter-spacing="0.5">NEWS2 / 20</text>
      </svg>
    `;
  }

  function buildMiniSparklineSVG(values, color = "#0284C7") {
    if (!values || values.length < 2) return "";
    const w = 52;
    const h = 20;
    const min = Math.min(...values, 0);
    const max = Math.max(...values, min + 1);
    const pts = values.map((v, i) => {
      const x = (i / (values.length - 1)) * (w - 4) + 2;
      const y = h - 3 - ((v - min) / (max - min)) * (h - 6);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    });
    const lastPt = pts[pts.length - 1].split(",");
    return `
      <svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true">
        <polyline fill="none" stroke="${esc(color)}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" points="${pts.join(" ")}"/>
        <circle cx="${lastPt[0]}" cy="${lastPt[1]}" r="2.3" fill="${esc(color)}"/>
      </svg>
    `;
  }

  function buildXaiWaterfallSVG(xai, maxRows = 10) {
    const attrs = (xai.attributions || []).slice(0, maxRows);
    const rowH = 30;
    const topPad = 24;
    const bottomPad = 28;
    const width = 620;
    const labelW = 195;
    const valW = 86;
    const chartW = width - labelW - valW - 14;
    const height = topPad + attrs.length * rowH + bottomPad;

    // Scale based on min/max running z
    const zPoints = [xai.base_logit, xai.final_logit];
    attrs.forEach((a) => zPoints.push(a.start_z, a.end_z));
    const minZ = Math.min(-3.5, Math.min(...zPoints) - 0.35);
    const maxZ = Math.max(1.5, Math.max(...zPoints) + 0.35);
    const span = Math.max(1, maxZ - minZ);
    const toX = (z) => labelW + ((z - minZ) / span) * chartW;
    const baseX = toX(xai.base_logit);
    const zeroX = toX(0);

    let rowsSvg = "";
    attrs.forEach((a, idx) => {
      const y = topPad + idx * rowH;
      const x1 = toX(Math.min(a.start_z, a.end_z));
      const x2 = toX(Math.max(a.start_z, a.end_z));
      const barW = Math.max(2.5, x2 - x1);
      const isRisk = a.contribution > 0.001;
      const isProt = a.contribution < -0.001;
      const barColor = isRisk ? (a.contribution >= 0.9 ? "#DC2626" : "#EA580C") : (isProt ? "#0284C7" : "#94A3B8");
      const signStr = `${a.contribution >= 0 ? "+" : ""}${a.contribution.toFixed(2)}`;
      const shortVal = a.value_label.length > 26 ? a.value_label.slice(0, 25) + "…" : a.value_label;

      rowsSvg += `
        <g>
          <text x="${labelW - 10}" y="${y + 12}" text-anchor="end" font-size="11.2" font-weight="700" fill="#0F172A">${esc(a.feature)}</text>
          <text x="${labelW - 10}" y="${y + 23}" text-anchor="end" font-size="9.6" fill="#64748B">${esc(shortVal)}</text>
          <line x1="${labelW}" y1="${y + 15}" x2="${labelW + chartW}" y2="${y + 15}" stroke="#F1F5F9" stroke-width="1"/>
          <rect x="${x1.toFixed(1)}" y="${y + 6}" width="${barW.toFixed(1)}" height="16" rx="3" fill="${barColor}"/>
          <text x="${(width - valW + 8).toFixed(1)}" y="${y + 18}" font-family="ui-monospace, monospace" font-size="11" font-weight="800" fill="${barColor}">${signStr}</text>
          <text x="${(width - 6).toFixed(1)}" y="${y + 18}" text-anchor="end" font-family="ui-monospace, monospace" font-size="10" fill="#64748B">${a.running_prob_pct.toFixed(0)}%</text>
        </g>
      `;
    });

    const finalX = toX(xai.final_logit);
    return `
      <svg viewBox="0 0 ${width} ${height}" width="100%" style="max-width:${width}px;display:block;" role="img" aria-label="XAI Waterfall Chart">
        <!-- Base & 50% threshold lines -->
        <line x1="${baseX.toFixed(1)}" y1="${topPad - 8}" x2="${baseX.toFixed(1)}" y2="${height - bottomPad + 6}" stroke="#64748B" stroke-dasharray="3 3" stroke-width="1.2"/>
        <text x="${baseX.toFixed(1)}" y="12" text-anchor="middle" font-size="9.5" font-weight="700" fill="#64748B">Base (${xai.base_rate_percent}%)</text>

        <line x1="${zeroX.toFixed(1)}" y1="${topPad - 8}" x2="${zeroX.toFixed(1)}" y2="${height - bottomPad + 6}" stroke="#CBD5E1" stroke-dasharray="2 2" stroke-width="1"/>
        <text x="${zeroX.toFixed(1)}" y="${height - 8}" text-anchor="middle" font-size="9.5" fill="#64748B">z=0 (50%)</text>

        <text x="${(width - valW + 8).toFixed(1)}" y="12" font-size="9.5" font-weight="700" fill="#64748B">Δz</text>
        <text x="${(width - 6).toFixed(1)}" y="12" text-anchor="end" font-size="9.5" font-weight="700" fill="#64748B">P(det)</text>

        ${rowsSvg}

        <!-- Final marker -->
        <line x1="${finalX.toFixed(1)}" y1="${topPad - 6}" x2="${finalX.toFixed(1)}" y2="${height - bottomPad + 6}" stroke="#0F172A" stroke-width="1.8"/>
        <text x="${Math.min(labelW + chartW - 30, Math.max(labelW + 30, finalX)).toFixed(1)}" y="${height - 8}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="10.2" font-weight="800" fill="#0F172A">Final z=${xai.final_logit.toFixed(2)} (${xai.final_percent}%)</text>
      </svg>
    `;
  }

  function buildDetailSparklineSVG(points, labels, color, unit) {
    const w = 280;
    const h = 76;
    const padL = 28;
    const padR = 10;
    const padT = 10;
    const padB = 18;
    if (!points.length) return `<div class="muted-sm">No readings</div>`;

    let min = Math.min(...points);
    let max = Math.max(...points);
    if (min === max) { min -= 2; max += 2; }
    const rng = max - min;
    const coords = points.map((v, i) => {
      const x = points.length === 1
        ? padL + (w - padL - padR) / 2
        : padL + (i / (points.length - 1)) * (w - padL - padR);
      const y = padT + (1 - (v - min) / rng) * (h - padT - padB);
      return { x, y, v, lbl: labels[i] || "" };
    });

    const linePts = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
    const areaPts = `${coords[0].x.toFixed(1)},${h - padB} ${linePts} ${coords[coords.length - 1].x.toFixed(1)},${h - padB}`;

    const dots = coords.map((c) =>
      `<circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="3" fill="${esc(color)}" stroke="#FFFFFF" stroke-width="1.2"/>`
    ).join("");

    const xLbls = coords.length >= 2
      ? `<text x="${coords[0].x.toFixed(1)}" y="${h - 4}" font-size="9" fill="#64748B">${esc(coords[0].lbl)}</text>
         <text x="${coords[coords.length - 1].x.toFixed(1)}" y="${h - 4}" text-anchor="end" font-size="9" fill="#64748B">${esc(coords[coords.length - 1].lbl)}</text>`
      : `<text x="${coords[0].x.toFixed(1)}" y="${h - 4}" text-anchor="middle" font-size="9" fill="#64748B">${esc(coords[0].lbl)}</text>`;

    return `
      <svg viewBox="0 0 ${w} ${h}" width="100%" style="display:block;">
        <line x1="${padL}" y1="${padT}" x2="${w - padR}" y2="${padT}" stroke="#F1F5F9"/>
        <line x1="${padL}" y1="${h - padB}" x2="${w - padR}" y2="${h - padB}" stroke="#E2E8F0"/>
        <text x="${padL - 4}" y="${padT + 4}" text-anchor="end" font-family="ui-monospace, monospace" font-size="9" fill="#64748B">${Math.round(max)}</text>
        <text x="${padL - 4}" y="${h - padB + 2}" text-anchor="end" font-family="ui-monospace, monospace" font-size="9" fill="#64748B">${Math.round(min)}</text>
        ${coords.length >= 2 ? `<polygon points="${areaPts}" fill="${esc(color)}" fill-opacity="0.10"/>` : ""}
        ${coords.length >= 2 ? `<polyline points="${linePts}" fill="none" stroke="${esc(color)}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>` : ""}
        ${dots}
        ${xLbls}
      </svg>
    `;
  }

  function buildDonutSVG(dist) {
    const total = dist.reduce((acc, d) => acc + d.count, 0);
    const size = 190;
    const cx = size / 2;
    const cy = size / 2;
    const r = 68;
    const circ = 2 * Math.PI * r;
    let offset = 0;

    let arcs = "";
    if (total === 0) {
      arcs = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="#E2E8F0" stroke-width="26"/>`;
    } else {
      dist.forEach((d) => {
        if (d.count <= 0) return;
        const len = (d.count / total) * circ;
        arcs += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${esc(d.color)}" stroke-width="26"
          stroke-dasharray="${len.toFixed(2)} ${circ.toFixed(2)}"
          stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 ${cx} ${cy})"/>`;
        offset += len;
      });
    }

    const legend = dist.map((d) => `
      <div class="legend-row">
        <div class="legend-left">
          <span class="legend-dot" style="background:${esc(d.color)}"></span>
          <span>ESI-${d.esi_level} ${esc(d.label)}</span>
        </div>
        <span class="mono"><strong>${d.count}</strong> <span class="muted-sm">(${d.percent}%)</span></span>
      </div>
    `).join("");

    return `
      <svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}" role="img" aria-label="ESI Distribution Donut Chart">
        ${arcs}
        <text x="${cx}" y="${cy + 4}" text-anchor="middle" font-family="ui-monospace, monospace" font-size="28" font-weight="900" fill="#0F172A">${total}</text>
        <text x="${cx}" y="${cy + 20}" text-anchor="middle" font-size="10" font-weight="700" fill="#64748B" letter-spacing="0.6">PATIENTS</text>
      </svg>
      <div class="donut-legend">${legend}</div>
    `;
  }

  function buildSafetyBarSVG(metrics) {
    const items = [
      { label: "Exact Match", val: metrics.exact_accuracy * 100, color: "#0284C7" },
      { label: "Within-1 Level", val: metrics.within_one_accuracy * 100, color: "#16A34A" },
      { label: "Over-Triage", val: metrics.over_triage_rate * 100, color: "#D97706" },
      { label: "Under-Triage", val: metrics.under_triage_rate * 100, color: "#DC2626" },
      { label: "Sensitivity", val: metrics.binary_high_acuity.sensitivity * 100, color: "#0F766E" },
      { label: "Specificity", val: metrics.binary_high_acuity.specificity * 100, color: "#4F46E5" },
    ];
    const w = 480;
    const h = 215;
    const labelW = 115;
    const barArea = w - labelW - 60;
    const rowH = 31;

    const rows = items.map((it, i) => {
      const y = 16 + i * rowH;
      const bw = Math.max(2, (it.val / 100) * barArea);
      return `
        <g>
          <text x="${labelW - 10}" y="${y + 15}" text-anchor="end" font-size="12" font-weight="600" fill="#334155">${esc(it.label)}</text>
          <rect x="${labelW}" y="${y + 3}" width="${barArea}" height="17" rx="4" fill="#F1F5F9"/>
          <rect x="${labelW}" y="${y + 3}" width="${bw.toFixed(1)}" height="17" rx="4" fill="${it.color}"/>
          <text x="${labelW + barArea + 8}" y="${y + 16}" font-family="ui-monospace, monospace" font-size="12" font-weight="800" fill="#0F172A">${it.val.toFixed(1)}%</text>
        </g>
      `;
    }).join("");

    return `<svg viewBox="0 0 ${w} ${h}" width="100%" style="max-width:${w}px;display:block;">${rows}</svg>`;
  }

  // -------------------------------------------------------------------------
  // Navigation & Tabs
  // -------------------------------------------------------------------------
  function switchTab(tabId) {
    state.activeTab = tabId;
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      const active = btn.dataset.tab === tabId;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabId}`);
    });
    if (tabId === "queue") refreshQueueAndDashboard();
    if (tabId === "analytics") refreshAnalytics();
    if (tabId === "predictor") triggerPredict(true);
  }

  // -------------------------------------------------------------------------
  // Load Reference Presets & Comorbidities
  // -------------------------------------------------------------------------
  async function loadPresets() {
    try {
      const data = await api("/api/presets");
      state.presets = data.presets || [];
      state.comorbidities = data.comorbidities || [];
      state.esiMeta = data.esi_meta || {};

      const presetBox = $("presetButtons");
      presetBox.innerHTML = state.presets.map((p) => `
        <button type="button" class="preset-btn" data-preset="${esc(p.id)}">
          <span>${esc(p.label)}</span>
          <span class="preset-tag">${esc(p.tag)}</span>
        </button>
      `).join("");

      const comorbBox = $("comorbidityCheckboxes");
      comorbBox.innerHTML = state.comorbidities.map((c) => `
        <label class="comorb-item">
          <input type="checkbox" name="comorbidity" value="${esc(c.code)}" />
          <span>${esc(c.label)}</span>
        </label>
      `).join("");

      // Populate ESI reference guide
      const refBox = $("esiRefList");
      refBox.innerHTML = [1, 2, 3, 4, 5].map((lvl) => {
        const m = state.esiMeta[String(lvl)];
        if (!m) return "";
        return `
          <div class="esi-ref-item">
            <span class="esi-badge esi-${lvl}">ESI-${lvl}</span>
            <div>
              <div style="font-weight:700;font-size:13px">${esc(m.label)} · <span class="mono muted-sm">${esc(m.target_time)}</span></div>
              <div style="font-size:12px;color:#475569">${esc(m.description)}</div>
            </div>
          </div>
        `;
      }).join("");
    } catch (err) {
      toast(`Failed to load presets: ${err.message}`, "error");
    }
  }

  // -------------------------------------------------------------------------
  // Tab 1: Dashboard & Queue
  // -------------------------------------------------------------------------
  async function refreshQueueAndDashboard() {
    try {
      const params = new URLSearchParams();
      if (state.esiFilter !== "all") params.set("esi", state.esiFilter);
      if (state.statusFilter !== "all") params.set("status", state.statusFilter);
      if (state.search.trim()) params.set("search", state.search.trim());
      params.set("sort", state.sort);

      const [dash, list] = await Promise.all([
        api("/api/dashboard"),
        api(`/api/patients?${params.toString()}`),
      ]);

      const k = dash.kpis;
      $("kpiActive").textContent = k.active_queue;
      $("kpiTotalSub").textContent = `${k.total_patients} total in registry`;
      $("kpiCritical").textContent = k.critical_esi_1_2;
      $("kpiHighNews2").textContent = k.high_news2_count;
      $("kpiAvgRisk").textContent = `${k.avg_deterioration_pct.toFixed(1)}%`;
      $("kpiAvgNews2Sub").textContent = `Mean active NEWS2: ${k.avg_news2}`;
      $("kpiOverrides").textContent = k.override_count;
      $("kpiReadingsSub").textContent = `${k.total_vitals_readings} vitals readings`;
      $("kpiWithin1").textContent = `${k.within_one_accuracy_pct.toFixed(1)}%`;
      $("kpiExactSub").textContent = `Exact match: ${k.exact_esi_accuracy_pct.toFixed(1)}%`;

      // High-risk alert banner
      const alertStrip = $("criticalAlertStrip");
      const activeAlerts = dash.high_risk_alerts || [];
      if (activeAlerts.length > 0) {
        const names = activeAlerts.slice(0, 3).map((p) => `${p.full_name} (ESI-${p.effective_esi}, NEWS2 ${p.news2_score})`).join(" · ");
        $("criticalAlertText").innerHTML = `<strong>${activeAlerts.length} High-Acuity Active Alert${activeAlerts.length > 1 ? "s" : ""}:</strong> ${esc(names)}`;
        alertStrip.classList.remove("hidden");
      } else {
        alertStrip.classList.add("hidden");
      }

      $("printMeta").textContent = `Generated ${new Date().toLocaleString()} · Active Queue: ${k.active_queue} · Critical ESI 1–2: ${k.critical_esi_1_2}`;

      state.patients = list.patients || [];
      renderQueueTable(state.patients);
    } catch (err) {
      toast(`Error loading triage queue: ${err.message}`, "error");
    }
  }

  function renderQueueTable(patients) {
    const body = $("queueTableBody");
    if (!patients.length) {
      body.innerHTML = `<tr><td colspan="8" class="empty-cell">No patients match the current filters.</td></tr>`;
      return;
    }

    body.innerHTML = patients.map((p) => {
      const v = p.latest_vitals;
      const rc = riskColor(p.deterioration_pct);
      const flags = (p.nlp_flags || []).slice(0, 2).map((f) =>
        `<span class="flag-chip flag-${esc(f.severity)}">${esc(f.label)}</span>`
      ).join("");
      const overrideTag = p.clinician_override_esi !== null
        ? `<div class="override-tag">OVR from ESI-${p.predicted_esi}</div>`
        : "";
      const delta = p.news2_delta || 0;
      const deltaHtml = delta > 0
        ? `<span class="delta-up">▲ +${delta}</span>`
        : (delta < 0 ? `<span class="delta-down">▼ ${delta}</span>` : `<span class="delta-flat">― 0</span>`);

      const spo2Warn = (p.copd_scale2 ? v.spo2 < 88 : v.spo2 <= 93) ? "vital-warn" : "";
      const rrWarn = (v.rr >= 25 || v.rr <= 8) ? "vital-warn" : "";
      const sbpWarn = (v.sbp <= 90 || v.sbp >= 220) ? "vital-warn" : "";
      const hrWarn = (v.hr >= 131 || v.hr <= 40) ? "vital-warn" : "";
      const acvpuWarn = v.acvpu !== "A" ? "vital-warn" : "";

      const stClass = `st-${p.status.replace(/ /g, "\\ ")}`;
      const spark = buildMiniSparklineSVG(p.news2_trend || [], rc);

      return `
        <tr class="clickable-row ${p.effective_esi === 1 ? "row-esi1" : ""}" data-patient-id="${p.id}">
          <td>
            <span class="esi-badge esi-${p.effective_esi}">ESI-${p.effective_esi}</span>
            <div style="font-size:10.5px;color:#64748B;margin-top:3px">${esc(p.effective_target_time)}</div>
            ${overrideTag}
          </td>
          <td>
            <div class="patient-name">${esc(p.full_name)}</div>
            <div class="patient-meta mono">${esc(p.mrn)} · ${p.age}y/${esc(p.sex)}${p.copd_scale2 ? " · COPD-S2" : ""}</div>
          </td>
          <td>
            <div class="complaint-text">${esc(p.chief_complaint)}</div>
            ${flags ? `<div class="chip-row">${flags}</div>` : ""}
          </td>
          <td>
            <div class="vitals-mini mono">
              <span class="${rrWarn}">RR <strong>${v.rr}</strong></span>
              <span class="${spo2Warn}">SpO₂ <strong>${v.spo2}%</strong>${v.supplemental_o2 ? " O₂" : ""}</span>
              <span class="${hrWarn}">HR <strong>${v.hr}</strong></span>
              <span class="${sbpWarn}">BP <strong>${v.sbp}/${v.dbp}</strong></span>
              <span>T <strong>${Number(v.temp_c).toFixed(1)}°</strong></span>
              <span class="${acvpuWarn}">ACVPU <strong>${esc(v.acvpu)}</strong></span>
            </div>
          </td>
          <td>
            <div class="news2-cell">
              <span class="news2-pill ${news2Class(p.news2_score)}">${p.news2_score}</span>
              <div>
                ${spark}
                <div>${deltaHtml}</div>
              </div>
            </div>
          </td>
          <td>
            <div class="risk-inline">
              <div class="risk-inline-val mono" style="color:${rc}">${p.deterioration_pct.toFixed(1)}%</div>
              <div class="risk-mini-track">
                <div class="risk-mini-fill" style="width:${Math.min(100, p.deterioration_pct)}%;background:${rc}"></div>
              </div>
              <div style="font-size:10.5px;color:#64748B;margin-top:2px">${esc(p.risk_band)}</div>
            </div>
          </td>
          <td>
            <span class="status-badge ${stClass}">${esc(p.status)}</span>
            <div class="zone-text">${esc(p.assigned_zone)}</div>
          </td>
          <td class="no-print">
            <button class="btn btn-secondary btn-sm btn-open-detail" data-patient-id="${p.id}">Open</button>
          </td>
        </tr>
      `;
    }).join("");
  }

  // -------------------------------------------------------------------------
  // Tab 2: Live Predictor
  // -------------------------------------------------------------------------
  function getFormPayload() {
    const selectedComorb = Array.from(document.querySelectorAll('input[name="comorbidity"]:checked')).map((el) => el.value);
    const gtVal = $("fGtEsi").value;
    return {
      full_name: $("fName").value.trim(),
      mrn: $("fMrn").value.trim() || undefined,
      age: Number($("fAge").value || 40),
      sex: $("fSex").value,
      chief_complaint: $("fComplaint").value.trim(),
      comorbidities: selectedComorb,
      pain_score: Number($("fPain").value || 0),
      copd_scale2: $("fCopd").checked,
      ground_truth_esi: gtVal ? Number(gtVal) : undefined,
      recorded_by: $("fNurse").value.trim() || "RN Triage Desk",
      vitals: {
        rr: Number($("fRR").value || 16),
        spo2: Number($("fSpo2").value || 98),
        supplemental_o2: $("fO2").checked,
        sbp: Number($("fSbp").value || 120),
        dbp: Number($("fDbp").value || 78),
        hr: Number($("fHr").value || 76),
        temp_c: Number($("fTemp").value || 36.8),
        acvpu: $("fAcvpu").value,
      },
    };
  }

  function applyPreset(presetId) {
    const preset = state.presets.find((p) => p.id === presetId);
    if (!preset) return;
    const d = preset.payload;
    $("fName").value = d.full_name;
    $("fMrn").value = "";
    $("fAge").value = d.age;
    $("fSex").value = d.sex;
    $("fComplaint").value = d.chief_complaint;
    $("fPain").value = d.pain_score;
    $("painValLabel").textContent = `${d.pain_score} / 10`;
    $("fCopd").checked = Boolean(d.copd_scale2);

    const v = d.vitals;
    $("fRR").value = v.rr;
    $("fSpo2").value = v.spo2;
    $("fO2").checked = Boolean(v.supplemental_o2);
    $("fSbp").value = v.sbp;
    $("fDbp").value = v.dbp;
    $("fHr").value = v.hr;
    $("fTemp").value = v.temp_c;
    $("fAcvpu").value = v.acvpu;

    const comorbSet = new Set(d.comorbidities || []);
    document.querySelectorAll('input[name="comorbidity"]').forEach((el) => {
      el.checked = comorbSet.has(el.value);
    });
    triggerPredict(true);
    toast(`Loaded preset: ${preset.label}`);
  }

  function triggerPredict(immediate = false) {
    clearTimeout(state.predictTimer);
    const run = async () => {
      try {
        const payload = getFormPayload();
        const result = await api("/api/predict", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        state.lastPrediction = result;
        renderPrediction(result);
      } catch {
        // Ignore transient typing states (e.g., partial numeric input)
      }
    };
    if (immediate) run();
    else state.predictTimer = setTimeout(run, 180);
  }

  function renderPrediction(r) {
    const hero = $("resultHeroCard");
    hero.style.borderLeftColor = r.esi_color;

    const badge = $("predEsiBadge");
    badge.innerHTML = `<span>ESI</span>${r.esi_level}`;
    badge.style.color = r.esi_color;
    badge.style.background = r.esi_bg;
    badge.style.borderColor = r.esi_color;

    $("predEsiTitle").textContent = `${r.esi_label} (${r.esi_short})`;
    $("predTargetTime").textContent = `Target response: ${r.target_time}`;
    $("predRulePath").textContent = `Trigger: ${r.rule_path}`;

    $("news2GaugeBox").innerHTML = buildNews2GaugeSVG(r.news2.total, r.news2.color);

    const det = r.deterioration;
    const rc = riskColor(det.percent);
    $("predRiskPct").textContent = `${det.percent.toFixed(1)}%`;
    $("predRiskPct").style.color = rc;
    $("predRiskFill").style.width = `${Math.min(100, det.percent)}%`;
    $("predRiskFill").style.background = rc;
    $("predRiskBand").textContent = `${det.risk_band} Risk · Base ${det.base_rate_percent}% · Hazard ${det.hazard_transform_percent}%`;

    $("predScaleBadge").textContent = r.news2.scale_used;
    const b = r.news2.breakdown;
    const v = r.news2.normalized_vitals;
    const tiles = [
      { lbl: "RR", val: `${v.rr}/m`, pts: b.rr },
      { lbl: "SpO₂", val: `${v.spo2}%`, pts: b.spo2 },
      { lbl: "O₂", val: v.supplemental_o2 ? "Yes" : "Air", pts: b.supplemental_o2 },
      { lbl: "SBP", val: `${v.sbp}`, pts: b.sbp },
      { lbl: "HR", val: `${v.hr}`, pts: b.hr },
      { lbl: "Temp", val: `${v.temp_c}°`, pts: b.temp_c },
      { lbl: "ACVPU", val: v.acvpu, pts: b.acvpu },
    ];
    $("news2BreakdownStrip").innerHTML = tiles.map((t) => `
      <div class="n2-tile pts-${Math.min(3, t.pts)}">
        <div class="n2-lbl">${esc(t.lbl)}</div>
        <div class="n2-val mono">${esc(t.val)}</div>
        <div class="n2-pts mono">+${t.pts}</div>
      </div>
    `).join("");

    $("xaiLogitBadge").textContent = `z = ${det.linear_z.toFixed(2)} (b₀ ${det.base_logit.toFixed(2)})`;
    $("xaiWaterfallContainer").innerHTML = buildXaiWaterfallSVG(r.xai, 10);

    const posChips = (r.nlp.flags || []).map((f) =>
      `<span class="flag-chip flag-${esc(f.severity)}">▲ ${esc(f.label)} ("${esc(f.matched_term)}")</span>`
    );
    const negChips = (r.nlp.negated_flags || []).map((f) =>
      `<span class="flag-chip flag-negated">Excluded: ${esc(f.matched_term)}</span>`
    );
    $("predNlpChips").innerHTML = [...posChips, ...negChips].join("") || `<span class="flag-chip flag-low">No clinical red flags detected</span>`;
    $("predJustification").textContent = r.clinical_justification;
    $("predActions").innerHTML = (r.recommended_actions || []).map((a) => `<li>${esc(a)}</li>`).join("");
  }

  // -------------------------------------------------------------------------
  // Tab 3: Analytics & Validation
  // -------------------------------------------------------------------------
  async function refreshAnalytics() {
    try {
      const [metrics, dash] = await Promise.all([
        api("/api/metrics"),
        api("/api/dashboard"),
      ]);
      const bin = metrics.binary_high_acuity;

      $("mCount").textContent = metrics.sample_count;
      $("mExactAcc").textContent = `${(metrics.exact_accuracy * 100).toFixed(1)}%`;
      $("mWithin1Acc").textContent = `${(metrics.within_one_accuracy * 100).toFixed(1)}%`;
      $("mSens").textContent = `${(bin.sensitivity * 100).toFixed(1)}%`;
      $("mSpecF1").textContent = `${(bin.specificity * 100).toFixed(0)}% / ${bin.f1.toFixed(2)}`;
      $("mKappa").textContent = metrics.weighted_kappa.toFixed(3);

      $("esiDonutChart").innerHTML = buildDonutSVG(dash.esi_distribution || []);
      $("safetyBarChart").innerHTML = buildSafetyBarSVG(metrics);

      // 5x5 Confusion Matrix
      const cm = metrics.confusion_matrix || [];
      let cmHtml = `<table class="cm-table"><thead><tr><th>GT \\ Pred</th>`;
      for (let j = 1; j <= 5; j++) cmHtml += `<th>ESI-${j}</th>`;
      cmHtml += `</tr></thead><tbody>`;
      for (let i = 0; i < 5; i++) {
        cmHtml += `<tr><th>ESI-${i + 1}</th>`;
        for (let j = 0; j < 5; j++) {
          const val = cm[i][j];
          const isDiag = i === j;
          let bg = "#F8FAFC";
          let col = "#64748B";
          if (val > 0 && isDiag) {
            bg = "#E0F2FE";
            col = "#0369A1";
          } else if (val > 0 && j > i) {
            bg = "#FEE2E2"; // under-triage
            col = "#B91C1C";
          } else if (val > 0 && j < i) {
            bg = "#FEF3C7"; // over-triage
            col = "#92400E";
          }
          cmHtml += `<td class="cm-cell ${isDiag ? "diag" : ""}" style="background:${bg};color:${col}">${val}</td>`;
        }
        cmHtml += `</tr>`;
      }
      cmHtml += `</tbody></table>`;
      cmHtml += `<div class="muted-sm" style="margin-top:8px">Blue border = Exact match · Amber = Over-triage (${metrics.over_triage_count}) · Red = Under-triage (${metrics.under_triage_count})</div>`;
      $("confusionMatrixContainer").innerHTML = cmHtml;

      // Binary Matrix
      $("binaryMatrixContainer").innerHTML = `
        <div class="binary-grid">
          <div class="bin-box good">
            <div class="bin-lbl">True Positive (ESI 1–2)</div>
            <div class="bin-val" style="color:#15803D">${bin.tp}</div>
            <div class="muted-sm">Correctly flagged critical</div>
          </div>
          <div class="bin-box warn">
            <div class="bin-lbl">False Negative (Missed)</div>
            <div class="bin-val" style="color:#DC2626">${bin.fn}</div>
            <div class="muted-sm">Under-triaged high acuity</div>
          </div>
          <div class="bin-box warn">
            <div class="bin-lbl">False Positive (Over-call)</div>
            <div class="bin-val" style="color:#D97706">${bin.fp}</div>
            <div class="muted-sm">Safe conservative escalation</div>
          </div>
          <div class="bin-box good">
            <div class="bin-lbl">True Negative (ESI 3–5)</div>
            <div class="bin-val" style="color:#0284C7">${bin.tn}</div>
            <div class="muted-sm">Correctly lower acuity</div>
          </div>
        </div>
        <div class="muted-sm mono" style="margin-bottom:8px">PPV: ${(bin.precision * 100).toFixed(1)}% · NPV: ${(bin.npv * 100).toFixed(1)}% · Macro-F1: ${metrics.macro_f1.toFixed(3)}</div>
      `;

      // Per-Class Table
      const pcRows = (metrics.per_class || []).map((c) => `
        <tr>
          <td><span class="esi-badge esi-${c.esi_level}">ESI-${c.esi_level}</span></td>
          <td class="mono">${c.support}</td>
          <td class="mono">${c.predicted_count}</td>
          <td class="mono">${(c.precision * 100).toFixed(0)}%</td>
          <td class="mono">${(c.recall * 100).toFixed(0)}%</td>
          <td class="mono"><strong>${c.f1.toFixed(2)}</strong></td>
        </tr>
      `).join("");
      $("perClassTableContainer").innerHTML = `
        <table class="clinical-table compact">
          <thead><tr><th>Level</th><th>Support</th><th>Pred</th><th>Prec</th><th>Recall</th><th>F1</th></tr></thead>
          <tbody>${pcRows}</tbody>
        </table>
      `;

      // Global Override Audit Feed
      const ovs = dash.recent_overrides || [];
      $("globalOverrideList").innerHTML = ovs.length
        ? ovs.map((o) => `
            <div class="override-feed-item">
              <div class="override-feed-head">
                <span>${esc(o.full_name)} <span class="mono muted-sm">(${esc(o.mrn)})</span> · ESI-${o.previous_esi} → ESI-${o.new_esi}</span>
                <span class="muted-sm mono">${formatDateTime(o.created_at)}</span>
              </div>
              <div>${esc(o.reason)}</div>
              <div class="muted-sm" style="margin-top:3px">Clinician: ${esc(o.clinician_name)}</div>
            </div>
          `).join("")
        : `<div class="muted-sm">No clinician overrides recorded yet.</div>`;
    } catch (err) {
      toast(`Failed to load analytics: ${err.message}`, "error");
    }
  }

  // -------------------------------------------------------------------------
  // Patient Detail Modal
  // -------------------------------------------------------------------------
  async function openPatientModal(patientId) {
    state.selectedPatientId = patientId;
    try {
      const p = await api(`/api/patients/${patientId}`);
      renderPatientModal(p);
      $("patientModal").classList.remove("hidden");
    } catch (err) {
      toast(`Could not load patient: ${err.message}`, "error");
    }
  }

  function closePatientModal() {
    $("patientModal").classList.add("hidden");
    state.selectedPatientId = null;
  }

  function renderPatientModal(p) {
    const a = p.assessment;
    const v = p.latest_vitals;
    const hist = p.vitals_history || [];
    const labels = hist.map((h) => formatTime(h.recorded_at));

    $("modalPatientMrn").textContent = `${p.mrn} · ${p.copd_scale2 ? "COPD Scale 2" : "Standard Scale 1"}`;
    $("modalPatientName").textContent = p.full_name;
    $("modalPatientMeta").textContent = `${p.age} yrs · ${p.sex} · ${p.status} · ${p.assigned_zone} · Updated ${formatDateTime(p.updated_at)}`;

    const ovNote = p.clinician_override_esi !== null
      ? `<div class="override-tag" style="margin-top:4px">Overridden from AI ESI-${p.predicted_esi}</div>`
      : "";

    const sparksHtml = `
      <div class="spark-card">
        <div class="spark-head"><span class="spark-title">NEWS2 Trend</span><span class="spark-val mono" style="color:${a.news2.color}">${p.news2_score}/20</span></div>
        ${buildDetailSparklineSVG(hist.map((h) => h.news2_score), labels, a.news2.color, "pts")}
      </div>
      <div class="spark-card">
        <div class="spark-head"><span class="spark-title">SpO₂ (%)</span><span class="spark-val mono">${v.spo2}%</span></div>
        ${buildDetailSparklineSVG(hist.map((h) => h.spo2), labels, "#0284C7", "%")}
      </div>
      <div class="spark-card">
        <div class="spark-head"><span class="spark-title">Heart Rate (bpm)</span><span class="spark-val mono">${v.hr}</span></div>
        ${buildDetailSparklineSVG(hist.map((h) => h.hr), labels, "#EA580C", "bpm")}
      </div>
      <div class="spark-card">
        <div class="spark-head"><span class="spark-title">Systolic BP</span><span class="spark-val mono">${v.sbp}/${v.dbp}</span></div>
        ${buildDetailSparklineSVG(hist.map((h) => h.sbp), labels, "#DC2626", "mmHg")}
      </div>
      <div class="spark-card">
        <div class="spark-head"><span class="spark-title">Resp. Rate (/min)</span><span class="spark-val mono">${v.rr}</span></div>
        ${buildDetailSparklineSVG(hist.map((h) => h.rr), labels, "#7C3AED", "/min")}
      </div>
      <div class="spark-card">
        <div class="spark-head"><span class="spark-title">Temperature (°C)</span><span class="spark-val mono">${Number(v.temp_c).toFixed(1)}°</span></div>
        ${buildDetailSparklineSVG(hist.map((h) => h.temp_c), labels, "#D97706", "°C")}
      </div>
    `;

    const auditHtml = (p.override_audit || []).length
      ? p.override_audit.map((ov) => `
          <div class="override-feed-item">
            <div class="override-feed-head">
              <span>ESI-${ov.previous_esi} → ESI-${ov.new_esi}</span>
              <span class="mono muted-sm">${formatDateTime(ov.created_at)}</span>
            </div>
            <div>${esc(ov.reason)}</div>
            <div class="muted-sm">By ${esc(ov.clinician_name)}</div>
          </div>
        `).join("")
      : `<div class="muted-sm">No clinician overrides logged for this patient.</div>`;

    const statusOptions = ["Waiting", "In Assessment", "Treatment", "Admitted", "Discharged"]
      .map((s) => `<option value="${s}" ${p.status === s ? "selected" : ""}>${s}</option>`)
      .join("");

    $("modalBody").innerHTML = `
      <div class="modal-summary-grid">
        <div class="m-stat">
          <div class="m-stat-lbl">Effective Priority</div>
          <div class="m-stat-val"><span class="esi-badge esi-${p.effective_esi}">ESI-${p.effective_esi} ${esc(p.effective_esi_label)}</span></div>
          ${ovNote}
        </div>
        <div class="m-stat">
          <div class="m-stat-lbl">NEWS2 Score</div>
          <div class="m-stat-val mono" style="color:${a.news2.color}">${p.news2_score} / 20</div>
          <div class="muted-sm">${esc(a.news2.risk_level)} Risk</div>
        </div>
        <div class="m-stat">
          <div class="m-stat-lbl">24h Deterioration</div>
          <div class="m-stat-val mono" style="color:${riskColor(p.deterioration_pct)}">${p.deterioration_pct.toFixed(1)}%</div>
          <div class="muted-sm">${esc(p.risk_band)} · z=${a.deterioration.linear_z.toFixed(2)}</div>
        </div>
        <div class="m-stat">
          <div class="m-stat-lbl">Status</div>
          <div style="margin-top:4px;display:flex;gap:6px;align-items:center">
            <select id="modalStatusSelect" style="flex:1;padding:5px 7px;border:1px solid #CBD5E1;border-radius:6px;font-size:12px">${statusOptions}</select>
            <button type="button" class="btn btn-secondary btn-sm no-print" id="btnUpdateStatus">Save</button>
          </div>
        </div>
      </div>

      <div class="justification-text" style="margin-top:0">
        <strong>Chief Complaint:</strong> ${esc(p.chief_complaint)}<br/>
        <strong>AI Rationale:</strong> ${esc(a.clinical_justification)}
      </div>

      <div class="card-header-sm"><h3>Longitudinal Vitals Sparklines (${hist.length} Readings)</h3></div>
      <div class="spark-grid">${sparksHtml}</div>

      <div class="card-header-sm"><h3>Explainable AI Attribution Waterfall</h3><span class="mono muted-sm">b₀=${a.xai.base_logit.toFixed(2)} → z=${a.xai.final_logit.toFixed(2)}</span></div>
      <div class="svg-container" style="margin-bottom:14px">${buildXaiWaterfallSVG(a.xai, 9)}</div>

      <div class="actions-header">Recommended Immediate Actions</div>
      <ol class="action-list" style="margin-bottom:16px">${(a.recommended_actions || []).map((act) => `<li>${esc(act)}</li>`).join("")}</ol>

      <div class="modal-split no-print">
        <!-- Add New Vitals Reading -->
        <form class="sub-panel" id="modalVitalsForm">
          <h4>Record New Vitals Reading</h4>
          <div class="form-grid-3">
            <div class="field"><label>RR</label><input type="number" id="mvRR" value="${v.rr}" min="4" max="70" class="mono" required/></div>
            <div class="field"><label>SpO₂ %</label><input type="number" id="mvSpo2" value="${v.spo2}" min="50" max="100" class="mono" required/></div>
            <div class="field"><label>HR</label><input type="number" id="mvHr" value="${v.hr}" min="20" max="250" class="mono" required/></div>
            <div class="field"><label>SBP</label><input type="number" id="mvSbp" value="${v.sbp}" min="40" max="280" class="mono" required/></div>
            <div class="field"><label>DBP</label><input type="number" id="mvDbp" value="${v.dbp}" min="20" max="180" class="mono" required/></div>
            <div class="field"><label>Temp °C</label><input type="number" id="mvTemp" value="${v.temp_c}" step="0.1" min="30" max="44" class="mono" required/></div>
          </div>
          <div class="form-grid-2">
            <div class="field">
              <label>ACVPU</label>
              <select id="mvAcvpu">
                ${["A", "C", "V", "P", "U"].map((c) => `<option value="${c}" ${v.acvpu === c ? "selected" : ""}>${c}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label>Recorded By</label>
              <input type="text" id="mvNurse" value="RN Reassessment" />
            </div>
          </div>
          <label class="switch-label" style="margin-bottom:10px">
            <input type="checkbox" id="mvO2" ${v.supplemental_o2 ? "checked" : ""}/>
            <span class="switch-ui"></span>
            <span>On Supplemental O₂</span>
          </label>
          <button type="submit" class="btn btn-primary btn-sm" style="width:100%">Log Vitals &amp; Recompute Risk</button>
        </form>

        <!-- Clinician Override Form -->
        <form class="sub-panel" id="modalOverrideForm">
          <h4>Clinician Override (Audited)</h4>
          <div class="form-grid-2">
            <div class="field">
              <label>Override ESI Level</label>
              <select id="moNewEsi">
                ${[1, 2, 3, 4, 5].map((l) => `<option value="${l}" ${p.effective_esi === l ? "selected" : ""}>ESI-${l} ${esc(state.esiMeta[String(l)]?.label || "")}</option>`).join("")}
              </select>
            </div>
            <div class="field">
              <label>Clinician Name</label>
              <input type="text" id="moClinician" value="Dr. Attending Physician" required />
            </div>
          </div>
          <div class="field">
            <label>Clinical Justification *</label>
            <textarea id="moReason" rows="3" placeholder="Explain clinical reasoning for overriding AI priority..." required></textarea>
          </div>
          <button type="submit" class="btn btn-secondary btn-sm" style="width:100%;border-color:#7C3AED;color:#6D28D9">Submit Audited Override</button>
        </form>
      </div>

      <div style="margin-top:16px">
        <h4 style="margin:0 0 8px;font-size:13px">Clinician Override Audit History</h4>
        ${auditHtml}
      </div>
    `;

    // Wire modal dynamic handlers
    $("btnUpdateStatus").addEventListener("click", async () => {
      try {
        const updated = await api(`/api/patients/${p.id}`, {
          method: "PUT",
          body: JSON.stringify({ status: $("modalStatusSelect").value }),
        });
        renderPatientModal(updated);
        refreshQueueAndDashboard();
        toast(`Status updated to ${updated.status}`, "success");
      } catch (err) {
        toast(err.message, "error");
      }
    });

    $("modalVitalsForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const updated = await api(`/api/patients/${p.id}/vitals`, {
          method: "POST",
          body: JSON.stringify({
            recorded_by: $("mvNurse").value.trim() || "RN Reassessment",
            vitals: {
              rr: Number($("mvRR").value),
              spo2: Number($("mvSpo2").value),
              supplemental_o2: $("mvO2").checked,
              sbp: Number($("mvSbp").value),
              dbp: Number($("mvDbp").value),
              hr: Number($("mvHr").value),
              temp_c: Number($("mvTemp").value),
              acvpu: $("mvAcvpu").value,
            },
          }),
        });
        renderPatientModal(updated);
        refreshQueueAndDashboard();
        toast(`Vitals recorded. New NEWS2: ${updated.news2_score}`, "success");
      } catch (err) {
        toast(err.message, "error");
      }
    });

    $("modalOverrideForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        const updated = await api(`/api/patients/${p.id}/override`, {
          method: "POST",
          body: JSON.stringify({
            new_esi: Number($("moNewEsi").value),
            clinician_name: $("moClinician").value.trim(),
            reason: $("moReason").value.trim(),
          }),
        });
        renderPatientModal(updated);
        refreshQueueAndDashboard();
        toast(`Audited override saved: ESI-${updated.effective_esi}`, "success");
      } catch (err) {
        toast(err.message, "error");
      }
    });
  }

  // -------------------------------------------------------------------------
  // Event Binding & Init
  // -------------------------------------------------------------------------
  function bindEvents() {
    // Tabs
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    // Topbar actions
    $("btnExportCsv").addEventListener("click", () => {
      window.location.href = "/api/export/csv";
      toast("Downloading neurotriage_queue.csv", "success");
    });
    $("btnPrintView").addEventListener("click", () => window.print());
    $("btnQuickNew").addEventListener("click", () => switchTab("predictor"));

    // Queue filters
    let searchTimer = null;
    $("searchInput").addEventListener("input", (e) => {
      state.search = e.target.value;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(refreshQueueAndDashboard, 180);
    });

    $("esiFilterPills").addEventListener("click", (e) => {
      const btn = e.target.closest(".pill");
      if (!btn) return;
      state.esiFilter = btn.dataset.esi;
      document.querySelectorAll("#esiFilterPills .pill").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      refreshQueueAndDashboard();
    });

    $("statusFilter").addEventListener("change", (e) => {
      state.statusFilter = e.target.value;
      refreshQueueAndDashboard();
    });

    $("sortSelect").addEventListener("change", (e) => {
      state.sort = e.target.value;
      refreshQueueAndDashboard();
    });

    // Queue table click delegation
    $("queueTableBody").addEventListener("click", (e) => {
      const row = e.target.closest("[data-patient-id]");
      if (!row) return;
      openPatientModal(Number(row.dataset.patientId));
    });

    // Preset buttons
    $("presetButtons").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-preset]");
      if (!btn) return;
      applyPreset(btn.dataset.preset);
    });

    // Live predictor inputs
    const form = $("predictorForm");
    form.addEventListener("input", (e) => {
      if (e.target.id === "fPain") {
        $("painValLabel").textContent = `${e.target.value} / 10`;
      }
      triggerPredict(false);
    });
    form.addEventListener("change", () => triggerPredict(true));

    $("btnResetForm").addEventListener("click", () => {
      form.reset();
      $("painValLabel").textContent = "6 / 10";
      triggerPredict(true);
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const payload = getFormPayload();
      if (!payload.full_name || !payload.chief_complaint) {
        toast("Patient name and chief complaint are required.", "error");
        return;
      }
      try {
        const created = await api("/api/patients", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        toast(`Admitted ${created.full_name} as ESI-${created.effective_esi} (${created.mrn})`, "success");
        switchTab("queue");
      } catch (err) {
        toast(`Admission failed: ${err.message}`, "error");
      }
    });

    // Modal controls
    $("btnCloseModal").addEventListener("click", closePatientModal);
    $("btnPrintPatient").addEventListener("click", () => window.print());
    $("patientModal").addEventListener("click", (e) => {
      if (e.target.id === "patientModal") closePatientModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !$("patientModal").classList.contains("hidden")) {
        closePatientModal();
      }
    });

    $("btnDeletePatient").addEventListener("click", async () => {
      if (!state.selectedPatientId) return;
      if (!window.confirm("Permanently remove this patient and all associated vitals/override logs?")) return;
      try {
        await api(`/api/patients/${state.selectedPatientId}`, { method: "DELETE" });
        toast("Patient record removed.", "success");
        closePatientModal();
        refreshQueueAndDashboard();
      } catch (err) {
        toast(err.message, "error");
      }
    });
  }

  async function init() {
    bindEvents();
    await loadPresets();
    try {
      await api("/api/health");
      $("engineStatus").innerHTML = `<span class="status-dot"></span><span>Engine Online</span>`;
    } catch {
      $("engineStatus").innerHTML = `<span class="status-dot" style="background:#DC2626"></span><span>API Offline</span>`;
    }
    await refreshQueueAndDashboard();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
