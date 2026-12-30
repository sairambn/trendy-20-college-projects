/* PhishGuard XAI — Offline SOC Single-Page Application (XSS-Safe, Zero CDN) */
"use strict";

(() => {
  const URL_PRESETS = {
    paypal_homograph: {
      url: "https://p\u0430yp\u0430l.com/signin/verify-account",
      note: "Preset: Cyrillic lookalike 'а' (U+0430) spoofing PayPal",
    },
    sbi_typosquat: {
      url: "http://sbi-kyc-verify.xyz/netbanking/otp-update?session=98a7f6c5d4e3&ref=urgent",
      note: "Preset: SBI brand impersonation with risky .xyz TLD",
    },
    apple_punycode: {
      url: "https://xn--pple-43d.com/icloud/unlock-password",
      note: "Preset: Punycode IDN homograph targeting Apple ID",
    },
    ip_at_redirect: {
      url: "http://198.51.100.42:8080/secure/login@paypal-verify.com//redirect?u=%68%74%74%70%3a%2f%2fevil.tk",
      note: "Preset: Raw IP host + non-standard port + @ credential redirect",
    },
    dga_entropy: {
      url: "http://x9k2m7q4z1w8v3b5.top/auth/login/microsoft/confirm?a=1&b=2&c=3&d=4&e=5",
      note: "Preset: High-entropy DGA domain on .top TLD",
    },
    legit_github: {
      url: "https://github.com/python/cpython",
      note: "Preset: Legitimate GitHub repository",
    },
    legit_hdfc: {
      url: "https://www.hdfcbank.com/personal/ways-to-bank/online-banking",
      note: "Preset: Verified official HDFC Bank portal",
    },
  };

  const EMAIL_PRESETS = {
    paypal_email: {
      channel: "email",
      sender: "PayPal Security <alerts@paypa1-support.xyz>",
      reply_to: "recover@mail-bounce.top",
      subject: "Final Warning: Your PayPal Account Has Been Suspended",
      body:
        "Dear Customer, we detected unauthorized login attempts. Your account will be suspended " +
        "within 24 hours unless you verify your account and confirm your password at " +
        "http://paypa1-support.xyz/secure/login?id=891234 immediately. Attached: statement.zip",
    },
    hdfc_sms: {
      channel: "sms",
      sender: "HDFC-ALERT <notify@hdfc-kyc-alert.click>",
      reply_to: "",
      subject: "Urgent KYC Update Required",
      body:
        "URGENT: Your HDFC bank account will be permanently blocked within 24 hours. " +
        "Complete KYC update and share OTP + PAN card details now: http://hdfc-kyc-update.top/verify",
    },
    m365_email: {
      channel: "email",
      sender: "Microsoft 365 Admin <admin@m1crosoft-security.tk>",
      reply_to: "harvest@drop-box-mail.ru",
      subject: "Immediate Action Required: Password Expires Today",
      body:
        "Your corporate mailbox expires today. Act immediately to avoid suspension. " +
        "Enter your password to keep your messages: http://login.microsoft.verify-portal.tk/signin",
    },
    legit_uni: {
      channel: "email",
      sender: "Department Chair <chair@university.edu>",
      reply_to: "chair@university.edu",
      subject: "Final-Year Project Viva Schedule — Semester 8",
      body:
        "Hello students, please bring your printed project report and live demonstration laptop " +
        "to Seminar Hall B at 10:00 AM on Monday. No links or uploads are required.",
    },
  };

  const TAB_TITLES = {
    overview: [
      "SOC Threat Overview",
      "Real-time explainable phishing URL, email, smishing & Unicode homograph detection",
    ],
    "url-scanner": [
      "Live URL Scanner",
      "24 lexical/structural features, Unicode confusable skeleton, Shannon entropy & Levenshtein check",
    ],
    "email-scanner": [
      "Email & SMS Smishing Lab",
      "Header spoofing, Reply-To mismatch, social-engineering lures & recursive embedded URL inspection",
    ],
    history: [
      "Scan History & Search",
      "Inspect, filter, export, or delete historical phishing and benchmark analyses",
    ],
    rules: [
      "Policy Rules (Allowlist / Blocklist)",
      "Deterministic SOC override rules evaluated before automated risk classification",
    ],
    benchmark: [
      "Benchmark Evaluation Lab",
      "Interactive confusion matrix, Precision/Recall/F1 metrics & threshold trade-off curve",
    ],
  };

  let activeChannel = "email";
  let historyTimer = null;

  // -------------------------------------------------------------------------
  // Security & Formatting Helpers
  // -------------------------------------------------------------------------

  function escapeHtml(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function scoreColor(score) {
    if (score >= 75) return "#EF4444";
    if (score >= 50) return "#FB923C";
    if (score >= 25) return "#F59E0B";
    return "#10B981";
  }

  function verdictBadge(verdict) {
    const v = String(verdict || "Safe");
    const cls =
      v === "Critical"
        ? "badge-critical"
        : v === "Phishing"
        ? "badge-phishing"
        : v === "Suspicious"
        ? "badge-suspicious"
        : "badge-safe";
    return `<span class="badge ${cls}">${escapeHtml(v)}</span>`;
  }

  function formatTime(iso) {
    if (!iso) return "—";
    return String(iso).replace("T", " ").replace("+00:00", "").slice(0, 19);
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.hidden = false;
    window.clearTimeout(showToast._t);
    showToast._t = window.setTimeout(() => {
      el.hidden = true;
    }, 3200);
  }

  async function apiFetch(url, options = {}) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.error || `Request failed (${resp.status})`);
    }
    return data;
  }

  // -------------------------------------------------------------------------
  // Bespoke SVG Visualizations (100% Offline, Crisp Vector)
  // -------------------------------------------------------------------------

  function renderGaugeSvg(score, label = "RISK SCORE") {
    const s = Math.max(0, Math.min(100, Number(score) || 0));
    const color = scoreColor(s);
    const radius = 72;
    const cx = 100;
    const cy = 96;
    const circumference = Math.PI * radius;
    const dashOffset = circumference * (1 - s / 100);

    return `
      <svg viewBox="0 0 200 124" width="200" height="124" role="img" aria-label="Risk score ${s} out of 100">
        <path d="M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}"
              fill="none" stroke="#1E293B" stroke-width="14" stroke-linecap="round"/>
        <path d="M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}"
              fill="none" stroke="${color}" stroke-width="14" stroke-linecap="round"
              stroke-dasharray="${circumference.toFixed(2)}"
              stroke-dashoffset="${dashOffset.toFixed(2)}"/>
        <text x="${cx}" y="${cy - 18}" text-anchor="middle" fill="#F8FAFC"
              font-family="JetBrains Mono, Consolas, monospace" font-size="34" font-weight="700">${s}</text>
        <text x="${cx}" y="${cy + 4}" text-anchor="middle" fill="#94A3B8"
              font-family="Inter, Segoe UI, sans-serif" font-size="10.5" letter-spacing="1.2">${escapeHtml(label)}</text>
      </svg>
    `;
  }

  function renderDonutSvg(dist) {
    const segments = [
      { key: "Safe", color: "#10B981", val: dist.Safe || 0 },
      { key: "Suspicious", color: "#F59E0B", val: dist.Suspicious || 0 },
      { key: "Phishing", color: "#FB923C", val: dist.Phishing || 0 },
      { key: "Critical", color: "#EF4444", val: dist.Critical || 0 },
    ];
    const total = segments.reduce((acc, s) => acc + s.val, 0);
    const r = 52;
    const c = 2 * Math.PI * r;
    let offset = 0;

    const arcs =
      total === 0
        ? `<circle cx="70" cy="70" r="${r}" fill="none" stroke="#1E293B" stroke-width="18"/>`
        : segments
            .filter((s) => s.val > 0)
            .map((s) => {
              const frac = s.val / total;
              const len = frac * c;
              const svgArc = `<circle cx="70" cy="70" r="${r}" fill="none" stroke="${s.color}"
                stroke-width="18" stroke-dasharray="${len.toFixed(2)} ${(c - len).toFixed(2)}"
                stroke-dashoffset="${(-offset).toFixed(2)}" transform="rotate(-90 70 70)"/>`;
              offset += len;
              return svgArc;
            })
            .join("");

    const legend = segments
      .map(
        (s) => `
        <div class="legend-row">
          <span><i class="dot" style="background:${s.color}"></i>${escapeHtml(s.key)}</span>
          <strong class="mono">${s.val}</strong>
        </div>`
      )
      .join("");

    return `
      <div class="donut-wrap">
        <svg viewBox="0 0 140 140" width="140" height="140" role="img" aria-label="Verdict distribution">
          ${arcs}
          <text x="70" y="67" text-anchor="middle" fill="#F8FAFC" font-family="JetBrains Mono, Consolas, monospace" font-size="22" font-weight="700">${total}</text>
          <text x="70" y="84" text-anchor="middle" fill="#94A3B8" font-size="10">SCANS</text>
        </svg>
        <div class="donut-legend">${legend}</div>
      </div>
    `;
  }

  function renderTimelineSvg(points) {
    const W = 540;
    const H = 195;
    const padL = 32;
    const padR = 14;
    const padT = 16;
    const padB = 30;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const maxVal = Math.max(3, ...points.map((p) => p.total));
    const slotW = plotW / Math.max(points.length, 1);
    const barW = Math.min(28, slotW * 0.62);

    const gridLines = [0, 0.5, 1]
      .map((f) => {
        const y = padT + plotH * (1 - f);
        const val = Math.round(maxVal * f);
        return `
          <line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#1F2A3E" stroke-dasharray="3 3"/>
          <text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="#64748B" font-size="10" font-family="JetBrains Mono, monospace">${val}</text>
        `;
      })
      .join("");

    const bars = points
      .map((p, idx) => {
        const x = padL + idx * slotW + (slotW - barW) / 2;
        let currY = padT + plotH;
        const stacks = [
          { val: p.safe, color: "#10B981" },
          { val: p.suspicious, color: "#F59E0B" },
          { val: p.malicious, color: "#EF4444" },
        ];
        const rects = stacks
          .filter((st) => st.val > 0)
          .map((st) => {
            const h = (st.val / maxVal) * plotH;
            currY -= h;
            return `<rect x="${x.toFixed(1)}" y="${currY.toFixed(1)}" width="${barW.toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${st.color}"/>`;
          })
          .join("");
        const labelX = padL + idx * slotW + slotW / 2;
        return `
          ${rects}
          <text x="${labelX.toFixed(1)}" y="${H - 10}" text-anchor="middle" fill="#94A3B8" font-size="9.5" font-family="JetBrains Mono, monospace">${escapeHtml(p.label)}</text>
        `;
      })
      .join("");

    return `
      <svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="10-day threat timeline">
        ${gridLines}
        ${bars}
      </svg>
    `;
  }

  function renderConfusionMatrixSvg(cm) {
    const tp = cm.tp || 0;
    const tn = cm.tn || 0;
    const fp = cm.fp || 0;
    const fn = cm.fn || 0;
    const maxV = Math.max(1, tp, tn, fp, fn);

    const cell = (x, y, val, title, sub, baseRgb) => {
      const alpha = (0.18 + 0.52 * (val / maxV)).toFixed(2);
      return `
        <rect x="${x}" y="${y}" width="160" height="86" rx="10"
              fill="rgba(${baseRgb}, ${alpha})" stroke="rgba(${baseRgb}, 0.65)" stroke-width="1.5"/>
        <text x="${x + 80}" y="${y + 38}" text-anchor="middle" fill="#F8FAFC"
              font-family="JetBrains Mono, monospace" font-size="28" font-weight="700">${val}</text>
        <text x="${x + 80}" y="${y + 58}" text-anchor="middle" fill="#E2E8F0"
              font-size="11" font-weight="600">${title}</text>
        <text x="${x + 80}" y="${y + 73}" text-anchor="middle" fill="#94A3B8" font-size="9.5">${sub}</text>
      `;
    };

    return `
      <svg viewBox="0 0 430 232" width="100%" style="max-width:440px" role="img" aria-label="Confusion Matrix">
        <text x="180" y="18" text-anchor="middle" fill="#94A3B8" font-size="11" font-weight="600">PREDICTED PHISHING</text>
        <text x="350" y="18" text-anchor="middle" fill="#94A3B8" font-size="11" font-weight="600">PREDICTED BENIGN</text>
        <text x="50" y="75" text-anchor="middle" fill="#94A3B8" font-size="10.5" font-weight="600" transform="rotate(-90 50 75)">ACTUAL PHISH</text>
        <text x="50" y="170" text-anchor="middle" fill="#94A3B8" font-size="10.5" font-weight="600" transform="rotate(-90 50 170)">ACTUAL BENIGN</text>
        ${cell(100, 30, tp, "True Positive (TP)", "Correctly caught", "16, 185, 129")}
        ${cell(270, 30, fn, "False Negative (FN)", "Missed phishing", "239, 68, 68")}
        ${cell(100, 126, fp, "False Positive (FP)", "False alarm", "245, 158, 11")}
        ${cell(270, 126, tn, "True Negative (TN)", "Correctly cleared", "34, 211, 238")}
      </svg>
    `;
  }

  function renderThresholdCurveSvg(curve, activeThreshold) {
    const W = 460;
    const H = 225;
    const padL = 40;
    const padR = 18;
    const padT = 18;
    const padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const xOf = (idx) => padL + (idx / Math.max(curve.length - 1, 1)) * plotW;
    const yOf = (val) => padT + (1 - val) * plotH;

    const grid = [0, 0.25, 0.5, 0.75, 1]
      .map((v) => {
        const y = yOf(v);
        return `
          <line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="#1F2A3E" stroke-dasharray="3 3"/>
          <text x="${padL - 7}" y="${y + 4}" text-anchor="end" fill="#64748B" font-size="10" font-family="JetBrains Mono, monospace">${Math.round(v * 100)}%</text>
        `;
      })
      .join("");

    const makeSeries = (field, color) => {
      const pts = curve.map((c, i) => `${xOf(i).toFixed(1)},${yOf(c[field]).toFixed(1)}`).join(" ");
      const dots = curve
        .map(
          (c, i) =>
            `<circle cx="${xOf(i).toFixed(1)}" cy="${yOf(c[field]).toFixed(1)}" r="${
              c.threshold === activeThreshold ? 5.5 : 3.5
            }" fill="${color}" stroke="#0A0F1A" stroke-width="1.5"/>`
        )
        .join("");
      return `<polyline fill="none" stroke="${color}" stroke-width="2.4" points="${pts}"/>${dots}`;
    };

    const labels = curve
      .map((c, i) => {
        const isActive = c.threshold === activeThreshold;
        const marker = isActive
          ? `<line x1="${xOf(i)}" y1="${padT}" x2="${xOf(i)}" y2="${padT + plotH}" stroke="#22D3EE" stroke-opacity="0.35" stroke-dasharray="4 3"/>`
          : "";
        return `${marker}<text x="${xOf(i).toFixed(1)}" y="${H - 12}" text-anchor="middle" fill="${
          isActive ? "#22D3EE" : "#94A3B8"
        }" font-weight="${isActive ? "700" : "400"}" font-size="10.5" font-family="JetBrains Mono, monospace">≥${c.threshold}</text>`;
      })
      .join("");

    return `
      <svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="Threshold curve">
        ${grid}
        ${labels}
        ${makeSeries("precision", "#10B981")}
        ${makeSeries("recall", "#F59E0B")}
        ${makeSeries("f1", "#22D3EE")}
      </svg>
    `;
  }

  // -------------------------------------------------------------------------
  // Tab Navigation
  // -------------------------------------------------------------------------

  function switchTab(tabId) {
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabId);
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabId}`);
    });
    const meta = TAB_TITLES[tabId] || TAB_TITLES.overview;
    document.getElementById("page-title").textContent = meta[0];
    document.getElementById("page-subtitle").textContent = meta[1];

    if (tabId === "overview") loadOverview();
    if (tabId === "history") loadHistory();
    if (tabId === "rules") loadRules();
    if (tabId === "benchmark") loadBenchmark();
  }

  // -------------------------------------------------------------------------
  // Shared Detailed Scan Result Renderer (XAI Report)
  // -------------------------------------------------------------------------

  function buildScanReportHtml(scan) {
    const f = scan.features || {};
    const homo = scan.homograph || {};
    const attrs = scan.attributions || [];
    const mitre = scan.mitre_tags || [];
    const rems = scan.remediations || [];
    const embedded = scan.embedded_urls || [];

    const ruleBanner = scan.rule_override
      ? `<div class="alert-banner ${
          scan.rule_override.rule_type === "block" ? "alert-crit" : "alert-safe"
        }">
          <strong>Policy Override Applied (${escapeHtml(scan.rule_override.rule_type.toUpperCase())}):</strong>
          Matched rule <span class="mono">${escapeHtml(scan.rule_override.pattern)}</span>
          (${escapeHtml(scan.rule_override.match_mode)}) — ${escapeHtml(scan.rule_override.note || "Manual SOC rule")}
        </div>`
      : "";

    const mitreHtml = mitre.length
      ? mitre
          .map(
            (m) =>
              `<span class="badge badge-cyan mono" title="${escapeHtml(m.tactic + " — " + m.name)}">${escapeHtml(
                m.id
              )} · ${escapeHtml(m.tactic)}</span>`
          )
          .join("")
      : `<span class="muted">No ATT&amp;CK techniques triggered</span>`;

    const maxAbs = Math.max(0.1, ...attrs.map((a) => Math.abs(Number(a.contribution) || 0)));
    const attrHtml = attrs.length
      ? attrs
          .map((a) => {
            const pct = Math.min(100, Math.round((Math.abs(a.contribution) / maxAbs) * 100));
            const isRisk = a.direction === "risk";
            const sign = isRisk ? "+" : "";
            return `
              <div class="attr-row">
                <div class="bar-meta">
                  <span><strong>${escapeHtml(a.label)}</strong> <span class="tag">${escapeHtml(a.category)}</span></span>
                  <span class="mono" style="color:${isRisk ? "#FCA5A5" : "#6EE7B7"}">${sign}${Number(
              a.contribution
            ).toFixed(2)} (${Number(a.impact_pct).toFixed(1)}%)</span>
                </div>
                <div class="bar-track">
                  <div class="bar-fill ${isRisk ? "bar-risk" : "bar-safe"}" style="width:${pct}%"></div>
                </div>
                <div class="attr-expl">${escapeHtml(a.explanation)}</div>
              </div>
            `;
          })
          .join("")
      : `<div class="muted">No significant risk or trust signals triggered.</div>`;

    let specificHtml = "";
    if (scan.scan_type === "url") {
      const confusables = homo.confusable_chars || [];
      const homoBox =
        homo.homograph_detected || homo.has_punycode || confusables.length || homo.matched_brand
          ? `
            <div class="card">
              <div class="card-head">
                <h3>Homograph &amp; Brand-Spoof Forensics</h3>
                <span class="badge ${homo.homograph_detected ? "badge-critical" : "badge-suspicious"}">
                  ${homo.homograph_detected ? "HOMOGRAPH DETECTED" : "BRAND CHECK"}
                </span>
              </div>
              <div class="feature-grid">
                <div class="feat-cell"><span class="feat-key">Decoded Host</span><span class="feat-val">${escapeHtml(homo.decoded_hostname || f.hostname || "—")}</span></div>
                <div class="feat-cell"><span class="feat-key">ASCII Skeleton</span><span class="feat-val accent">${escapeHtml(homo.skeleton_sld || "—")}</span></div>
                <div class="feat-cell"><span class="feat-key">Unicode Scripts</span><span class="feat-val ${homo.mixed_scripts ? "flag-bad" : ""}">${escapeHtml((homo.scripts || []).join(", ") || "LATIN")}</span></div>
                <div class="feat-cell"><span class="feat-key">Matched Brand</span><span class="feat-val ${homo.matched_brand && !homo.official_brand ? "flag-bad" : "flag-good"}">${escapeHtml(homo.matched_brand || homo.official_brand || "None")}</span></div>
                <div class="feat-cell"><span class="feat-key">Edit Distance</span><span class="feat-val">${homo.levenshtein_distance !== null && homo.levenshtein_distance !== undefined ? escapeHtml(homo.levenshtein_distance) : "—"}</span></div>
                <div class="feat-cell"><span class="feat-key">Brand Similarity</span><span class="feat-val">${homo.brand_similarity ? Math.round(homo.brand_similarity * 100) + "%" : "—"}</span></div>
              </div>
              ${
                confusables.length
                  ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Glyph</th><th>Codepoint</th><th>Looks Like</th><th>Unicode Name</th></tr></thead><tbody>${confusables
                      .map(
                        (c) => `<tr>
                          <td class="mono" style="font-size:16px;color:#FCA5A5">${escapeHtml(c.char)}</td>
                          <td class="mono">${escapeHtml(c.codepoint)}</td>
                          <td class="mono accent">${escapeHtml(c.looks_like)}</td>
                          <td>${escapeHtml(c.name)}</td>
                        </tr>`
                      )
                      .join("")}</tbody></table></div>`
                  : ""
              }
            </div>
          `
          : "";

      const featCells = [
        ["URL Length", f.url_length, f.url_length > 75 ? "flag-warn" : ""],
        ["Subdomain Depth", f.subdomain_depth, f.subdomain_depth >= 3 ? "flag-bad" : ""],
        ["TLD", f.tld ? "." + f.tld : "—", f.has_risky_tld ? "flag-bad" : ""],
        ["Domain Entropy", f.domain_entropy, f.domain_entropy >= 3.6 ? "flag-bad" : ""],
        ["Path Entropy", f.path_entropy, f.path_entropy >= 4.2 ? "flag-warn" : ""],
        ["Query Entropy", f.query_entropy, f.query_entropy >= 4.2 ? "flag-warn" : ""],
        ["IP Address Host", f.has_ip_host ? `Yes (${f.ip_type})` : "No", f.has_ip_host ? "flag-bad" : "flag-good"],
        ["@ Symbol", f.has_at_symbol ? "Yes" : "No", f.has_at_symbol ? "flag-bad" : "flag-good"],
        ["// Redirect", f.has_double_slash_redirect ? "Yes" : "No", f.has_double_slash_redirect ? "flag-warn" : ""],
        ["URL Shortener", f.is_shortener ? "Yes" : "No", f.is_shortener ? "flag-warn" : ""],
        ["Punycode (xn--)", f.uses_punycode ? "Yes" : "No", f.uses_punycode ? "flag-bad" : ""],
        ["Non-Std Port", f.has_non_standard_port ? f.port : "No", f.has_non_standard_port ? "flag-bad" : ""],
        ["Transport", (f.scheme || "").toUpperCase(), f.is_http_only ? "flag-warn" : "flag-good"],
        ["Hyphens (Host)", f.hyphen_count_host, f.hyphen_count_host >= 2 ? "flag-warn" : ""],
        ["Digit Ratio", Math.round((f.digit_ratio_host || 0) * 100) + "%", f.digit_ratio_host > 0.25 ? "flag-warn" : ""],
        ["Percent-Encoded", Math.round((f.percent_encoding_ratio || 0) * 100) + "%", f.percent_encoding_ratio > 0.08 ? "flag-warn" : ""],
        ["Query Params", f.query_param_count, f.query_param_count >= 4 ? "flag-warn" : ""],
        ["Lure Keywords", (f.suspicious_keywords || []).length ? f.suspicious_keywords.slice(0, 4).join(", ") : "None", (f.suspicious_keywords || []).length ? "flag-bad" : "flag-good"],
      ];

      specificHtml = `
        ${homoBox}
        <div class="card">
          <div class="card-head">
            <h3>Extracted URL Features &amp; Shannon Entropy</h3>
            <span class="tag mono">Pure Python Stdlib</span>
          </div>
          <div class="feature-grid">
            ${featCells
              .map(
                ([k, v, cls]) =>
                  `<div class="feat-cell"><span class="feat-key">${escapeHtml(k)}</span><span class="feat-val ${cls}">${escapeHtml(v)}</span></div>`
              )
              .join("")}
          </div>
        </div>
      `;
    } else {
      const embeddedTable = embedded.length
        ? `
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Extracted URL</th><th>Risk Score</th><th>Verdict</th><th>Spoof / Brand</th></tr></thead>
              <tbody>
                ${embedded
                  .map(
                    (u) => `<tr>
                      <td class="cell-target" title="${escapeHtml(u.url)}">${escapeHtml(u.url)}</td>
                      <td class="mono" style="color:${scoreColor(u.risk_score)}">${u.risk_score}/100</td>
                      <td>${verdictBadge(u.verdict)}</td>
                      <td>${escapeHtml(u.homograph_detected ? "Homograph" : u.matched_brand || "—")}</td>
                    </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        `
        : `<div class="muted">No embedded URLs detected in message body.</div>`;

      specificHtml = `
        <div class="card">
          <div class="card-head">
            <h3>Email / Smishing Forensic Indicators</h3>
            <span class="tag mono">${escapeHtml(String(f.channel || scan.scan_type).toUpperCase())}</span>
          </div>
          <div class="feature-grid">
            <div class="feat-cell"><span class="feat-key">Sender Domain</span><span class="feat-val">${escapeHtml(f.sender_domain || "—")}</span></div>
            <div class="feat-cell"><span class="feat-key">Reply-To Mismatch</span><span class="feat-val ${f.reply_to_mismatch ? "flag-bad" : "flag-good"}">${f.reply_to_mismatch ? "YES (" + escapeHtml(f.reply_domain) + ")" : "No"}</span></div>
            <div class="feat-cell"><span class="feat-key">Display Brand Spoof</span><span class="feat-val ${f.display_brand_spoof ? "flag-bad" : "flag-good"}">${f.display_brand_spoof ? "YES (" + escapeHtml(f.spoofed_brand) + ")" : "No"}</span></div>
            <div class="feat-cell"><span class="feat-key">Urgency Phrases</span><span class="feat-val ${f.urgency_hit_count ? "flag-warn" : "flag-good"}">${escapeHtml(f.urgency_hit_count || 0)} hit(s)</span></div>
            <div class="feat-cell"><span class="feat-key">Credential/OTP Lures</span><span class="feat-val ${f.credential_hit_count ? "flag-bad" : "flag-good"}">${escapeHtml(f.credential_hit_count || 0)} hit(s)</span></div>
            <div class="feat-cell"><span class="feat-key">Risky Attachments</span><span class="feat-val ${(f.attachment_hits || []).length ? "flag-bad" : "flag-good"}">${escapeHtml((f.attachment_hits || []).join(", ") || "None")}</span></div>
          </div>
          <div style="margin-top:4px">
            <div class="feat-key" style="margin-bottom:6px">Recursively Scanned Embedded URLs (${embedded.length})</div>
            ${embeddedTable}
          </div>
        </div>
      `;
    }

    return `
      ${ruleBanner}
      <div class="card">
        <div class="report-hero">
          <div style="display:flex;justify-content:center">${renderGaugeSvg(scan.risk_score, "RISK SCORE / 100")}</div>
          <div class="report-summary">
            <div class="pill-row">
              ${verdictBadge(scan.verdict)}
              <span class="badge-type">${escapeHtml(scan.scan_type)}</span>
              <span class="tag mono">Confidence: ${Math.round((scan.confidence || 0) * 100)}%</span>
              ${scan.id ? `<span class="tag mono">Scan #${escapeHtml(scan.id)}</span>` : ""}
              <span class="tag mono">${escapeHtml(formatTime(scan.created_at))}</span>
            </div>
            <div class="target-box">${escapeHtml(scan.target)}</div>
            ${scan.subject ? `<div class="muted" style="font-size:12.5px"><strong>Subject / Note:</strong> ${escapeHtml(scan.subject)}</div>` : ""}
            <div class="pill-row">${mitreHtml}</div>
          </div>
        </div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-head">
            <h3>XAI Feature Attributions (Weighted Logit)</h3>
            <span class="tag mono">z = ${scan.raw_logit !== null && scan.raw_logit !== undefined ? escapeHtml(scan.raw_logit) : "—"}</span>
          </div>
          <div class="list-bars">${attrHtml}</div>
        </div>
        <div class="card">
          <div class="card-head">
            <h3>SOC Remediation Steps</h3>
            <span class="tag">Actionable</span>
          </div>
          <ul class="remediation-list">
            ${rems.map((step) => `<li>${escapeHtml(step)}</li>`).join("")}
          </ul>
        </div>
      </div>

      ${specificHtml}
    `;
  }

  // -------------------------------------------------------------------------
  // Tab Loaders
  // -------------------------------------------------------------------------

  async function loadOverview() {
    try {
      const data = await apiFetch("/api/dashboard");
      const k = data.kpis;

      document.getElementById("overview-kpis").innerHTML = `
        <div class="kpi-card" style="--kpi-accent:#22D3EE">
          <span class="kpi-label">Total Scans</span>
          <span class="kpi-value">${k.total_scans}</span>
          <span class="kpi-sub">URL · Email · SMS</span>
        </div>
        <div class="kpi-card" style="--kpi-accent:#EF4444">
          <span class="kpi-label">Threats Blocked</span>
          <span class="kpi-value" style="color:#FCA5A5">${k.threats_detected}</span>
          <span class="kpi-sub">${k.suspicious_count} suspicious · ${k.safe_count} safe</span>
        </div>
        <div class="kpi-card" style="--kpi-accent:#F59E0B">
          <span class="kpi-label">Homograph / IDN</span>
          <span class="kpi-value" style="color:#FCD34D">${k.homograph_hits}</span>
          <span class="kpi-sub">Unicode &amp; punycode detections</span>
        </div>
        <div class="kpi-card" style="--kpi-accent:#10B981">
          <span class="kpi-label">Benchmark F1</span>
          <span class="kpi-value" style="color:#6EE7B7">${k.detection_f1}%</span>
          <span class="kpi-sub">Accuracy ${k.benchmark_accuracy}%</span>
        </div>
        <div class="kpi-card" style="--kpi-accent:#22D3EE">
          <span class="kpi-label">Policy Rules</span>
          <span class="kpi-value">${k.rules_count}</span>
          <span class="kpi-sub">${k.block_rules} block · ${k.allow_rules} allow</span>
        </div>
      `;

      document.getElementById("overview-gauge").innerHTML = renderGaugeSvg(
        Math.round(k.avg_risk_score),
        "AVG RISK SCORE"
      );
      document.getElementById("overview-donut").innerHTML = renderDonutSvg(data.verdict_distribution);
      document.getElementById("overview-metrics-mini").innerHTML = `
        <div class="mini-tile"><span class="val" style="color:#6EE7B7">${k.benchmark_accuracy}%</span><span class="lbl">Accuracy</span></div>
        <div class="mini-tile"><span class="val accent">${k.detection_f1}%</span><span class="lbl">F1 Score</span></div>
        <div class="mini-tile"><span class="val">${data.type_distribution.url || 0}</span><span class="lbl">URL Scans</span></div>
        <div class="mini-tile"><span class="val">${(data.type_distribution.email || 0) + (data.type_distribution.sms || 0)}</span><span class="lbl">Email / SMS</span></div>
      `;

      document.getElementById("overview-timeline").innerHTML = renderTimelineSvg(data.timeline || []);

      const maxMitre = Math.max(1, ...(data.top_mitre || []).map((m) => m.count));
      document.getElementById("overview-mitre").innerHTML = (data.top_mitre || []).length
        ? data.top_mitre
            .map(
              (m) => `
            <div class="bar-item">
              <div class="bar-meta">
                <span><strong class="mono accent">${escapeHtml(m.id)}</strong> ${escapeHtml(m.name)}</span>
                <span class="mono">${m.count}</span>
              </div>
              <div class="bar-track"><div class="bar-fill bar-cyan" style="width:${Math.round(
                (m.count / maxMitre) * 100
              )}%"></div></div>
            </div>`
            )
            .join("")
        : `<div class="muted">No MITRE mappings recorded yet.</div>`;

      const maxFeat = Math.max(1, ...(data.top_features || []).map((f) => f.count));
      document.getElementById("overview-features").innerHTML = (data.top_features || []).length
        ? data.top_features
            .map(
              (f) => `
            <div class="bar-item">
              <div class="bar-meta">
                <span>${escapeHtml(f.label)}</span>
                <span class="mono">${f.count}</span>
              </div>
              <div class="bar-track"><div class="bar-fill bar-risk" style="width:${Math.round(
                (f.count / maxFeat) * 100
              )}%"></div></div>
            </div>`
            )
            .join("")
        : `<div class="muted">Run scans to populate feature frequency.</div>`;

      document.getElementById("overview-recent-body").innerHTML = (data.recent_scans || [])
        .map(
          (s) => `
          <tr class="clickable-row" data-inspect-id="${s.id}" style="cursor:pointer">
            <td class="cell-target" title="${escapeHtml(s.target)}">${escapeHtml(s.target)}</td>
            <td><span class="badge-type">${escapeHtml(s.scan_type)}</span></td>
            <td class="mono" style="color:${scoreColor(s.risk_score)}">${s.risk_score}</td>
            <td>${verdictBadge(s.verdict)}</td>
          </tr>`
        )
        .join("");
    } catch (err) {
      showToast("Dashboard error: " + err.message);
    }
  }

  async function runUrlScan(url, note = "") {
    const container = document.getElementById("url-result-container");
    const btn = document.getElementById("url-submit-btn");
    btn.disabled = true;
    btn.textContent = "Scanning...";
    try {
      const scan = await apiFetch("/api/scan/url", {
        method: "POST",
        body: JSON.stringify({ url, note }),
      });
      container.innerHTML = buildScanReportHtml(scan);
      showToast(`URL scanned: ${scan.verdict} (${scan.risk_score}/100)`);
    } catch (err) {
      container.innerHTML = `<div class="alert-banner alert-crit">${escapeHtml(err.message)}</div>`;
    } finally {
      btn.disabled = false;
      btn.textContent = "Run XAI Scan";
    }
  }

  async function runEmailScan(payload) {
    const container = document.getElementById("email-result-container");
    const btn = document.getElementById("email-submit-btn");
    btn.disabled = true;
    btn.textContent = "Analyzing...";
    try {
      const scan = await apiFetch("/api/scan/email", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      container.innerHTML = buildScanReportHtml(scan);
      showToast(`Message analyzed: ${scan.verdict} (${scan.risk_score}/100)`);
    } catch (err) {
      container.innerHTML = `<div class="alert-banner alert-crit">${escapeHtml(err.message)}</div>`;
    } finally {
      btn.disabled = false;
      btn.textContent = "Analyze Message";
    }
  }

  async function loadHistory() {
    const q = document.getElementById("history-search").value.trim();
    const type = document.getElementById("history-type").value;
    const verdict = document.getElementById("history-verdict").value;
    const params = new URLSearchParams({ q, type, verdict, limit: "200" });
    try {
      const data = await apiFetch("/api/scans?" + params.toString());
      document.getElementById("history-count").textContent = `${data.count} record${data.count === 1 ? "" : "s"}`;
      const tbody = document.getElementById("history-body");
      if (!data.scans.length) {
        tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:#94A3B8;padding:24px">No scans match your filter criteria.</td></tr>`;
        return;
      }
      tbody.innerHTML = data.scans
        .map(
          (s) => `
          <tr>
            <td class="mono muted">#${s.id}</td>
            <td class="mono" style="font-size:11.5px;white-space:nowrap">${escapeHtml(formatTime(s.created_at))}</td>
            <td><span class="badge-type">${escapeHtml(s.scan_type)}</span></td>
            <td class="cell-target" title="${escapeHtml(s.target)}">${escapeHtml(s.target)}</td>
            <td class="mono" style="color:${scoreColor(s.risk_score)};font-weight:700">${s.risk_score}</td>
            <td>${verdictBadge(s.verdict)}</td>
            <td class="mono" style="font-size:11px;color:#22D3EE">${escapeHtml((s.mitre_tags || []).map((m) => m.id).slice(0, 2).join(", ") || "—")}</td>
            <td class="no-print" style="white-space:nowrap">
              <button class="btn btn-secondary btn-sm" type="button" data-inspect-id="${s.id}">Inspect</button>
              <button class="btn btn-danger btn-sm" type="button" data-delete-scan="${s.id}">Delete</button>
            </td>
          </tr>`
        )
        .join("");
    } catch (err) {
      showToast("History error: " + err.message);
    }
  }

  async function loadRules() {
    try {
      const data = await apiFetch("/api/rules");
      document.getElementById("rules-count").textContent = `${data.count} rule${data.count === 1 ? "" : "s"}`;
      const tbody = document.getElementById("rules-body");
      if (!data.rules.length) {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:#94A3B8;padding:22px">No policy rules configured.</td></tr>`;
        return;
      }
      tbody.innerHTML = data.rules
        .map(
          (r) => `
          <tr>
            <td><span class="badge ${r.rule_type === "block" ? "badge-critical" : "badge-safe"}">${escapeHtml(r.rule_type.toUpperCase())}</span></td>
            <td><span class="badge-type">${escapeHtml(r.match_mode)}</span></td>
            <td class="mono">${escapeHtml(r.pattern)}</td>
            <td class="muted">${escapeHtml(r.note || "—")}</td>
            <td class="mono" style="font-size:11.5px">${escapeHtml(formatTime(r.created_at))}</td>
            <td class="no-print"><button class="btn btn-danger btn-sm" type="button" data-delete-rule="${r.id}">Remove</button></td>
          </tr>`
        )
        .join("");
    } catch (err) {
      showToast("Rules error: " + err.message);
    }
  }

  async function loadBenchmark() {
    const threshold = Number(document.getElementById("bench-threshold").value) || 50;
    document.getElementById("bench-threshold-val").textContent = String(threshold);
    try {
      const data = await apiFetch(`/api/benchmark?threshold=${threshold}`);
      const m = data.metrics;
      document.getElementById("bench-kpis").innerHTML = `
        <div class="kpi-card" style="--kpi-accent:#22D3EE">
          <span class="kpi-label">Accuracy</span>
          <span class="kpi-value">${(m.accuracy * 100).toFixed(1)}%</span>
          <span class="kpi-sub">${m.confusion_matrix.tp + m.confusion_matrix.tn}/${m.total} correct</span>
        </div>
        <div class="kpi-card" style="--kpi-accent:#10B981">
          <span class="kpi-label">Precision</span>
          <span class="kpi-value" style="color:#6EE7B7">${(m.precision * 100).toFixed(1)}%</span>
          <span class="kpi-sub">Low false alarms</span>
        </div>
        <div class="kpi-card" style="--kpi-accent:#F59E0B">
          <span class="kpi-label">Recall (TPR)</span>
          <span class="kpi-value" style="color:#FCD34D">${(m.recall * 100).toFixed(1)}%</span>
          <span class="kpi-sub">Threat capture rate</span>
        </div>
        <div class="kpi-card" style="--kpi-accent:#22D3EE">
          <span class="kpi-label">F1 Score</span>
          <span class="kpi-value accent">${(m.f1 * 100).toFixed(1)}%</span>
          <span class="kpi-sub">Harmonic mean</span>
        </div>
        <div class="kpi-card" style="--kpi-accent:#EF4444">
          <span class="kpi-label">False Pos. Rate</span>
          <span class="kpi-value">${(m.fpr * 100).toFixed(1)}%</span>
          <span class="kpi-sub">Specificity ${(m.specificity * 100).toFixed(1)}%</span>
        </div>
      `;

      document.getElementById("bench-matrix").innerHTML = renderConfusionMatrixSvg(m.confusion_matrix);
      document.getElementById("bench-curve").innerHTML = renderThresholdCurveSvg(
        m.threshold_curve || [],
        threshold
      );
      document.getElementById("bench-sample-count").textContent = `${data.samples.length} samples`;
      document.getElementById("bench-samples-body").innerHTML = data.samples
        .map(
          (s) => `
          <tr class="clickable-row" data-inspect-id="${s.id}" style="cursor:pointer">
            <td><span class="badge-type">${escapeHtml(s.scan_type)}</span></td>
            <td class="cell-target" title="${escapeHtml(s.target)}">${escapeHtml(s.target)}</td>
            <td><span class="badge ${s.label === "phishing" ? "badge-critical" : "badge-safe"}">${escapeHtml(s.label)}</span></td>
            <td class="mono" style="color:${scoreColor(s.risk_score)}">${s.risk_score}</td>
            <td class="mono">${escapeHtml(s.predicted)}</td>
            <td><span class="badge ${s.correct ? "badge-safe" : "badge-critical"}">${s.correct ? "PASS" : "MISS"}</span></td>
          </tr>`
        )
        .join("");
    } catch (err) {
      showToast("Benchmark error: " + err.message);
    }
  }

  async function openInspectModal(scanId) {
    try {
      const scan = await apiFetch(`/api/scans/${scanId}`);
      document.getElementById("modal-title").textContent = `Detailed XAI Report — Scan #${scan.id}`;
      document.getElementById("modal-body").innerHTML = buildScanReportHtml(scan);
      document.getElementById("detail-modal").hidden = false;
    } catch (err) {
      showToast("Failed to load scan details: " + err.message);
    }
  }

  function closeModal() {
    document.getElementById("detail-modal").hidden = true;
  }

  // -------------------------------------------------------------------------
  // Event Wiring (No Inline JS — Strict CSP Compliant)
  // -------------------------------------------------------------------------

  function init() {
    // Sidebar tab buttons
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    // Quick navigation buttons
    document.getElementById("btn-quick-scan").addEventListener("click", () => {
      switchTab("url-scanner");
      document.getElementById("url-input").focus();
    });
    document.getElementById("btn-print").addEventListener("click", () => window.print());
    document.querySelectorAll("[data-jump]").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.jump));
    });

    // URL scanner form
    document.getElementById("url-scan-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const url = document.getElementById("url-input").value.trim();
      const note = document.getElementById("url-note-input").value.trim();
      if (url) runUrlScan(url, note);
    });

    // One-click URL attack presets
    document.querySelectorAll("[data-url-preset]").forEach((chip) => {
      chip.addEventListener("click", () => {
        const preset = URL_PRESETS[chip.dataset.urlPreset];
        if (!preset) return;
        document.getElementById("url-input").value = preset.url;
        document.getElementById("url-note-input").value = preset.note;
        runUrlScan(preset.url, preset.note);
      });
    });

    // Email / SMS channel toggle
    document.querySelectorAll("[data-channel]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeChannel = btn.dataset.channel;
        document.querySelectorAll("[data-channel]").forEach((b) =>
          b.classList.toggle("active", b === btn)
        );
      });
    });

    // Email scanner form
    document.getElementById("email-scan-form").addEventListener("submit", (e) => {
      e.preventDefault();
      runEmailScan({
        channel: activeChannel,
        sender: document.getElementById("email-sender").value.trim(),
        reply_to: document.getElementById("email-reply-to").value.trim(),
        subject: document.getElementById("email-subject").value.trim(),
        body: document.getElementById("email-body").value.trim(),
      });
    });

    document.getElementById("email-clear-btn").addEventListener("click", () => {
      document.getElementById("email-scan-form").reset();
      document.getElementById("email-result-container").innerHTML =
        `<div class="empty-state"><p>Paste an email or SMS message above to analyze.</p></div>`;
    });

    // One-click Email/SMS presets
    document.querySelectorAll("[data-email-preset]").forEach((chip) => {
      chip.addEventListener("click", () => {
        const p = EMAIL_PRESETS[chip.dataset.emailPreset];
        if (!p) return;
        activeChannel = p.channel;
        document.querySelectorAll("[data-channel]").forEach((b) =>
          b.classList.toggle("active", b.dataset.channel === p.channel)
        );
        document.getElementById("email-sender").value = p.sender;
        document.getElementById("email-reply-to").value = p.reply_to;
        document.getElementById("email-subject").value = p.subject;
        document.getElementById("email-body").value = p.body;
        runEmailScan(p);
      });
    });

    // History filters
    document.getElementById("history-search").addEventListener("input", () => {
      window.clearTimeout(historyTimer);
      historyTimer = window.setTimeout(loadHistory, 220);
    });
    document.getElementById("history-type").addEventListener("change", loadHistory);
    document.getElementById("history-verdict").addEventListener("change", loadHistory);

    // Rules form
    document.getElementById("rule-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const fb = document.getElementById("rule-feedback");
      try {
        await apiFetch("/api/rules", {
          method: "POST",
          body: JSON.stringify({
            rule_type: document.getElementById("rule-type").value,
            match_mode: document.getElementById("rule-mode").value,
            pattern: document.getElementById("rule-pattern").value.trim(),
            note: document.getElementById("rule-note").value.trim(),
          }),
        });
        document.getElementById("rule-pattern").value = "";
        document.getElementById("rule-note").value = "";
        fb.className = "feedback ok";
        fb.textContent = "Rule saved successfully.";
        fb.hidden = false;
        loadRules();
      } catch (err) {
        fb.className = "feedback err";
        fb.textContent = err.message;
        fb.hidden = false;
      }
    });

    // Benchmark threshold slider
    document.getElementById("bench-threshold").addEventListener("input", loadBenchmark);

    // Delegated click handler for Inspect / Delete actions
    document.body.addEventListener("click", async (e) => {
      const delScanBtn = e.target.closest("[data-delete-scan]");
      if (delScanBtn) {
        e.stopPropagation();
        const id = delScanBtn.dataset.deleteScan;
        if (!window.confirm(`Delete scan #${id}?`)) return;
        try {
          await apiFetch(`/api/scans/${id}`, { method: "DELETE" });
          showToast(`Deleted scan #${id}`);
          loadHistory();
        } catch (err) {
          showToast("Delete failed: " + err.message);
        }
        return;
      }

      const delRuleBtn = e.target.closest("[data-delete-rule]");
      if (delRuleBtn) {
        const id = delRuleBtn.dataset.deleteRule;
        try {
          await apiFetch(`/api/rules/${id}`, { method: "DELETE" });
          showToast(`Removed rule #${id}`);
          loadRules();
        } catch (err) {
          showToast("Remove failed: " + err.message);
        }
        return;
      }

      const inspectEl = e.target.closest("[data-inspect-id]");
      if (inspectEl) {
        openInspectModal(inspectEl.dataset.inspectId);
      }
    });

    // Modal close
    document.getElementById("modal-close").addEventListener("click", closeModal);
    document.getElementById("detail-modal").addEventListener("click", (e) => {
      if (e.target.id === "detail-modal") closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeModal();
    });

    // Initial load
    loadOverview();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
