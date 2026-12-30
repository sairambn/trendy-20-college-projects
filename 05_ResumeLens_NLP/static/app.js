/* ==========================================================================
   ResumeLens NLP — Offline Editorial SPA (Zero Dependencies, Strict XSS Safety)
   ========================================================================== */

(() => {
  "use strict";

  const state = {
    jobs: [],
    resumes: [],
    analyses: [],
    taxonomy: null,
    currentAnalysis: null,
    skillFilter: "all",
    activeTab: "dashboard",
  };

  const TAB_META = {
    dashboard: { eyebrow: "Editorial Analytics", title: "Overview Dashboard" },
    analyzer: { eyebrow: "Semantic Matching", title: "Live Resume–JD Analyzer" },
    ranker: { eyebrow: "Shortlist Intelligence", title: "Batch Candidate Ranker" },
    jobs: { eyebrow: "Role Repository", title: "Job Descriptions" },
    resumes: { eyebrow: "Talent Repository", title: "Resume Library" },
    history: { eyebrow: "Audit & Knowledge Base", title: "History & Taxonomy" },
  };

  // ---------------- Security & Utility Helpers ----------------

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function tierClass(tier) {
    const t = String(tier || "").toLowerCase();
    if (t.includes("strong")) return "tier-strong";
    if (t.includes("good")) return "tier-good";
    if (t.includes("moderate")) return "tier-moderate";
    return "tier-needs";
  }

  function scoreColor(score) {
    if (score >= 76) return "#059669";
    if (score >= 60) return "#1D4ED8";
    if (score >= 45) return "#D97706";
    return "#DC2626";
  }

  function toast(message, kind = "info") {
    const wrap = document.getElementById("toastContainer");
    if (!wrap) return;
    const el = document.createElement("div");
    el.className = `toast ${kind}`;
    el.textContent = message;
    wrap.appendChild(el);
    setTimeout(() => {
      el.remove();
    }, 3400);
  }

  async function api(url, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (options.body && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    const resp = await fetch(url, { ...options, headers });
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.error || `Request failed (${resp.status})`);
    }
    return data;
  }

  // ---------------- Navigation ----------------

  function switchTab(tabName) {
    if (!TAB_META[tabName]) return;
    state.activeTab = tabName;

    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabName);
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabName}`);
    });

    document.getElementById("pageEyebrow").textContent = TAB_META[tabName].eyebrow;
    document.getElementById("pageTitle").textContent = TAB_META[tabName].title;
    document.getElementById("sidebar").classList.remove("open");

    if (tabName === "dashboard") loadDashboard();
    if (tabName === "ranker") {
      populateRankerSelect();
      if (state.jobs.length && !document.getElementById("rankTableBody").children.length) {
        runBatchRank();
      }
    }
    if (tabName === "history") loadHistoryAndTaxonomy();
  }

  // ---------------- Data Loading ----------------

  async function refreshLibraries() {
    const [jobsData, resumesData] = await Promise.all([
      api("/api/jobs"),
      api("/api/resumes"),
    ]);
    state.jobs = jobsData.jobs || [];
    state.resumes = resumesData.resumes || [];
    populateAnalyzerSelects();
    populateRankerSelect();
    renderJobsGrid();
    renderResumesGrid();
  }

  async function loadDashboard() {
    try {
      const data = await api("/api/dashboard");
      const kpis = data.kpis || {};
      const tax = data.taxonomy || {};

      document.getElementById("sidebarTaxonomyStat").textContent =
        `${tax.total_skills || 0} skills · ${tax.total_synonyms || 0} synonyms`;

      document.getElementById("dashboardKpis").innerHTML = `
        <div class="kpi-card accent-primary">
          <div class="kpi-label">Avg Match Score</div>
          <div class="kpi-value">${escapeHtml(kpis.avg_match_score)}%</div>
          <div class="kpi-note">Across ${escapeHtml(kpis.total_analyses)} runs</div>
        </div>
        <div class="kpi-card accent-emerald">
          <div class="kpi-label">Strong Matches</div>
          <div class="kpi-value">${escapeHtml(kpis.strong_matches)}</div>
          <div class="kpi-note">Composite score &ge; 76%</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Avg ATS Readiness</div>
          <div class="kpi-value">${escapeHtml(kpis.avg_ats_score)}%</div>
          <div class="kpi-note">Structure &amp; metrics audit</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Active Roles</div>
          <div class="kpi-value">${escapeHtml(kpis.total_jobs)}</div>
          <div class="kpi-note">${escapeHtml(kpis.total_resumes)} resumes in library</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Skill Taxonomy</div>
          <div class="kpi-value">${escapeHtml(tax.total_skills || 0)}</div>
          <div class="kpi-note">${escapeHtml(tax.category_count || 0)} categories · ${escapeHtml(tax.total_synonyms || 0)} aliases</div>
        </div>
      `;

      document.getElementById("distTotalBadge").textContent = `${kpis.total_analyses} runs`;
      renderScoreDistributionChart(data.score_distribution || []);
      renderSkillGapChart(data.top_skill_gaps || []);
      renderRolesOverview(data.job_overview || []);
      renderTierBreakdown(data.tier_distribution || {}, kpis.total_analyses || 0);
      renderRecentAnalyses(data.recent_analyses || []);
    } catch (err) {
      toast(`Failed to load dashboard: ${err.message}`, "error");
    }
  }

  // ---------------- Pure SVG Chart Builders ----------------

  function renderScoreDistributionChart(buckets) {
    const el = document.getElementById("scoreDistChart");
    const width = 520;
    const height = 225;
    const pad = { top: 24, right: 18, bottom: 38, left: 36 };
    const plotW = width - pad.left - pad.right;
    const plotH = height - pad.top - pad.bottom;
    const maxVal = Math.max(1, ...buckets.map((b) => b.count));

    const gridLines = [0, 0.25, 0.5, 0.75, 1]
      .map((frac) => {
        const y = pad.top + plotH * (1 - frac);
        const tick = Math.round(maxVal * frac);
        return `
          <line x1="${pad.left}" y1="${y}" x2="${width - pad.right}" y2="${y}" stroke="#E6E3DC" stroke-dasharray="3 3" />
          <text x="${pad.left - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#6B7280">${tick}</text>
        `;
      })
      .join("");

    const slotW = plotW / Math.max(1, buckets.length);
    const barW = Math.min(56, slotW * 0.62);

    const bars = buckets
      .map((b, i) => {
        const h = (b.count / maxVal) * plotH;
        const x = pad.left + i * slotW + (slotW - barW) / 2;
        const y = pad.top + (plotH - h);
        return `
          <g>
            <rect x="${x}" y="${y}" width="${barW}" height="${Math.max(h, b.count ? 4 : 0)}" rx="6" fill="${escapeHtml(b.color)}" opacity="0.9">
              <title>${escapeHtml(b.label)}: ${escapeHtml(b.count)} analyses</title>
            </rect>
            <text x="${x + barW / 2}" y="${Math.max(pad.top - 6, y - 6)}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#111827">${escapeHtml(b.count)}</text>
            <text x="${x + barW / 2}" y="${height - 14}" text-anchor="middle" font-size="11" fill="#4B5563">${escapeHtml(b.label)}</text>
          </g>
        `;
      })
      .join("");

    el.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" width="100%" height="${height}" role="img" aria-label="Composite score distribution bar chart">
        ${gridLines}
        <line x1="${pad.left}" y1="${pad.top + plotH}" x2="${width - pad.right}" y2="${pad.top + plotH}" stroke="#D4D0C7" />
        ${bars}
      </svg>
    `;
  }

  function renderSkillGapChart(gaps) {
    const el = document.getElementById("skillGapChart");
    if (!gaps.length) {
      el.innerHTML = `<div class="empty-sub" style="padding:36px 0;text-align:center;">No missing skill gaps recorded yet.</div>`;
      return;
    }
    const items = gaps.slice(0, 7);
    const maxCount = Math.max(1, ...items.map((g) => g.count));
    const rowH = 30;
    const width = 520;
    const labelW = 148;
    const height = items.length * rowH + 18;
    const barArea = width - labelW - 52;

    const rows = items
      .map((g, i) => {
        const y = i * rowH + 10;
        const bw = (g.count / maxCount) * barArea;
        return `
          <g>
            <text x="${labelW - 10}" y="${y + 15}" text-anchor="end" font-size="11.5" font-weight="600" fill="#111827">${escapeHtml(g.skill)}</text>
            <rect x="${labelW}" y="${y + 4}" width="${barArea}" height="15" rx="7" fill="#F4F2EC" />
            <rect x="${labelW}" y="${y + 4}" width="${Math.max(8, bw)}" height="15" rx="7" fill="#DC2626" opacity="0.86">
              <title>${escapeHtml(g.skill)}: missing in ${escapeHtml(g.count)} analyses</title>
            </rect>
            <text x="${labelW + barArea + 10}" y="${y + 15}" font-size="11.5" font-weight="700" fill="#991B1B">${escapeHtml(g.count)}×</text>
          </g>
        `;
      })
      .join("");

    el.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" width="100%" height="${height}" role="img" aria-label="Top missing skill gaps chart">
        ${rows}
      </svg>
    `;
  }

  function renderRolesOverview(roles) {
    const wrap = document.getElementById("dashboardRolesList");
    if (!roles.length) {
      wrap.innerHTML = `<div class="empty-sub">No job descriptions yet.</div>`;
      return;
    }
    wrap.innerHTML = roles
      .map(
        (r) => `
        <button class="role-compact-item" type="button" data-jump-rank="${escapeHtml(r.id)}">
          <div style="text-align:left;">
            <div class="role-compact-title">${escapeHtml(r.title)}</div>
            <div class="role-compact-sub">${escapeHtml(r.company || "Internal Role")} · ${escapeHtml(r.skill_count)} skills · ${escapeHtml(r.analyses_count)} runs</div>
          </div>
          <span class="chip chip-primary">${r.avg_score ? `${escapeHtml(r.avg_score)}% avg` : "Rank →"}</span>
        </button>
      `
      )
      .join("");
  }

  function renderTierBreakdown(tiers, total) {
    const wrap = document.getElementById("tierBreakdown");
    const defs = [
      { key: "Strong Match", color: "#059669", desc: "76–100%" },
      { key: "Good Match", color: "#1D4ED8", desc: "60–75%" },
      { key: "Moderate Match", color: "#D97706", desc: "45–59%" },
      { key: "Needs Work", color: "#DC2626", desc: "0–44%" },
    ];
    wrap.innerHTML = defs
      .map((d) => {
        const count = tiers[d.key] || 0;
        const pct = total ? Math.round((count / total) * 100) : 0;
        return `
          <div class="tier-row">
            <div class="tier-row-head">
              <span>${escapeHtml(d.key)} <span style="color:#6B7280;font-weight:400;">(${escapeHtml(d.desc)})</span></span>
              <span class="score-mono">${escapeHtml(count)} (${pct}%)</span>
            </div>
            <div class="progress-track">
              <div class="progress-fill" style="width:${pct}%;background:${d.color};"></div>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function renderRecentAnalyses(rows) {
    const tbody = document.getElementById("recentAnalysesBody");
    if (!rows.length) {
      tbody.innerHTML = `<tr><td colspan="8" style="text-align:center;color:#6B7280;padding:24px;">No analyses saved yet.</td></tr>`;
      return;
    }
    tbody.innerHTML = rows
      .map(
        (r) => `
        <tr>
          <td><strong>${escapeHtml(r.candidate_name)}</strong></td>
          <td>${escapeHtml(r.job_title)}</td>
          <td><span class="score-mono" style="color:${scoreColor(r.composite_score)};">${escapeHtml(r.composite_score)}%</span></td>
          <td class="score-mono">${escapeHtml(r.skill_coverage)}%</td>
          <td class="score-mono">${escapeHtml(r.tfidf_similarity)}%</td>
          <td class="score-mono">${escapeHtml(r.ats_score)}%</td>
          <td><span class="tier-badge ${tierClass(r.match_tier)}">${escapeHtml(r.match_tier)}</span></td>
          <td class="no-print"><button class="btn btn-outline btn-sm" type="button" data-open-analysis="${escapeHtml(r.id)}">Open</button></td>
        </tr>
      `
      )
      .join("");
  }

  // ---------------- Analyzer Tab ----------------

  function populateAnalyzerSelects() {
    const resSel = document.getElementById("selectResume");
    const jobSel = document.getElementById("selectJob");
    const prevR = resSel.value;
    const prevJ = jobSel.value;

    resSel.innerHTML =
      `<option value="">— Paste custom resume —</option>` +
      state.resumes
        .map((r) => `<option value="${escapeHtml(r.id)}">${escapeHtml(r.candidate_name)} (${escapeHtml(r.target_role || "Resume")})</option>`)
        .join("");

    jobSel.innerHTML =
      `<option value="">— Paste custom JD —</option>` +
      state.jobs
        .map((j) => `<option value="${escapeHtml(j.id)}">${escapeHtml(j.title)} — ${escapeHtml(j.company || "Company")}</option>`)
        .join("");

    if (prevR) resSel.value = prevR;
    if (prevJ) jobSel.value = prevJ;
  }

  function syncResumeSelection() {
    const id = Number(document.getElementById("selectResume").value);
    const rec = state.resumes.find((r) => r.id === id);
    if (rec) {
      document.getElementById("inputCandidateName").value = rec.candidate_name;
      document.getElementById("inputResumeText").value = rec.content;
    }
  }

  function syncJobSelection() {
    const id = Number(document.getElementById("selectJob").value);
    const rec = state.jobs.find((j) => j.id === id);
    if (rec) {
      document.getElementById("inputJobTitle").value = rec.title;
      document.getElementById("inputJobText").value = rec.description;
    }
  }

  async function runAnalysis() {
    const resumeId = document.getElementById("selectResume").value;
    const jobId = document.getElementById("selectJob").value;
    const candidateName = document.getElementById("inputCandidateName").value.trim();
    const jobTitle = document.getElementById("inputJobTitle").value.trim();
    const resumeText = document.getElementById("inputResumeText").value.trim();
    const jobText = document.getElementById("inputJobText").value.trim();
    const save = document.getElementById("chkSaveAnalysis").checked;

    if (!resumeText || resumeText.length < 20) {
      toast("Please select a resume or paste at least 20 characters.", "error");
      return;
    }
    if (!jobText || jobText.length < 20) {
      toast("Please select a job description or paste at least 20 characters.", "error");
      return;
    }

    const btn = document.getElementById("btnRunAnalysis");
    btn.disabled = true;
    btn.textContent = "Analyzing...";
    try {
      const result = await api("/api/analyze", {
        method: "POST",
        body: JSON.stringify({
          resume_id: resumeId || null,
          job_id: jobId || null,
          candidate_name: candidateName,
          job_title: jobTitle,
          resume_text: resumeText,
          job_text: jobText,
          save,
        }),
      });
      state.currentAnalysis = result;
      state.skillFilter = "all";
      renderAnalysisResult(result);
      toast(save ? "Analysis complete & saved to history!" : "Analysis complete!", "success");
    } catch (err) {
      toast(`Analysis error: ${err.message}`, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Run Semantic Analysis";
    }
  }

  function renderRadialScoreRing(score, tier) {
    const radius = 74;
    const circumference = 2 * Math.PI * radius;
    const clamped = Math.max(0, Math.min(100, Number(score) || 0));
    const offset = circumference - (clamped / 100) * circumference;
    const color = scoreColor(clamped);

    document.getElementById("radialScoreRing").innerHTML = `
      <svg class="ring-svg" viewBox="0 0 180 180" role="img" aria-label="Composite match score ${escapeHtml(clamped)} percent">
        <circle cx="90" cy="90" r="${radius}" fill="none" stroke="#ECEAE4" stroke-width="14" />
        <circle id="ringAnimCircle" class="ring-progress" cx="90" cy="90" r="${radius}" fill="none"
          stroke="${color}" stroke-width="14" stroke-linecap="round"
          stroke-dasharray="${circumference.toFixed(2)}"
          stroke-dashoffset="${circumference.toFixed(2)}"
          transform="rotate(-90 90 90)" />
        <text x="90" y="88" text-anchor="middle" font-family="Georgia, serif" font-size="38" font-weight="700" fill="#111827">${escapeHtml(clamped)}%</text>
        <text x="90" y="112" text-anchor="middle" font-size="11" font-weight="700" letter-spacing="0.08em" fill="#6B7280">MATCH SCORE</text>
      </svg>
      <div style="font-size:11.5px;color:#6B7280;margin-top:2px;">${escapeHtml(tier)}</div>
    `;

    // Trigger smooth animation on next frame
    requestAnimationFrame(() => {
      const circle = document.getElementById("ringAnimCircle");
      if (circle) circle.style.strokeDashoffset = String(offset.toFixed(2));
    });
  }

  function renderAnalysisResult(res) {
    document.getElementById("analysisEmptyState").classList.add("hidden");
    document.getElementById("analysisResults").classList.remove("hidden");

    renderRadialScoreRing(res.composite_score, res.match_tier);

    const badge = document.getElementById("resultTierBadge");
    badge.className = `tier-badge ${tierClass(res.match_tier)}`;
    badge.textContent = res.match_tier;

    document.getElementById("resultHeading").textContent =
      `${res.candidate_name || "Candidate"} → ${res.job_title || "Target Role"}`;
    document.getElementById("resultSummary").textContent = res.summary || "";

    const bk = res.breakdown || {};
    const bars = [
      { label: "Weighted Skill Coverage (42%)", val: bk.skill_coverage, color: "#059669" },
      { label: "TF-IDF Cosine Similarity (28%)", val: bk.tfidf_similarity, color: "#1D4ED8" },
      { label: "ATS Readiness Audit (18%)", val: bk.ats_readiness, color: "#0284C7" },
      { label: "STAR Bullet Impact (12%)", val: bk.star_impact, color: "#D97706" },
    ];
    document.getElementById("resultBreakdownBars").innerHTML = bars
      .map(
        (b) => `
        <div class="bk-item">
          <div class="bk-head"><span>${escapeHtml(b.label)}</span><span>${escapeHtml(b.val)}%</span></div>
          <div class="progress-track">
            <div class="progress-fill" style="width:${Math.min(100, b.val || 0)}%;background:${b.color};"></div>
          </div>
        </div>
      `
      )
      .join("");

    const sim = res.similarity || {};
    const resStats = res.nlp_stats?.resume || {};
    document.getElementById("resultTelemetry").innerHTML = `
      <span>Corpus Docs: ${escapeHtml(sim.corpus_size)}</span>
      <span>Vocab Size: ${escapeHtml(sim.vocabulary_size)}</span>
      <span>Cosine: ${escapeHtml(sim.cosine_similarity)}</span>
      <span>Resume Tokens: ${escapeHtml(resStats.filtered_unigram_count)} uni + ${escapeHtml(resStats.bigram_count)} bi</span>
      <span>Word Count: ${escapeHtml(res.ats?.word_count)}</span>
    `;

    renderSkillMatrix(res.skills || {});
    renderTfidfPanel(sim);
    renderAtsPanel(res.ats || {});
    renderStarHeatmap(res.ats || {});
    renderRoadmap(res.roadmap || []);
  }

  function renderSkillMatrix(skillsData) {
    const synBanner = document.getElementById("synonymBanner");
    const syns = skillsData.synonym_normalizations || {};
    const synEntries = Object.entries(syns);
    if (synEntries.length) {
      synBanner.classList.remove("hidden");
      synBanner.innerHTML =
        `<strong>Synonym Normalization Applied:</strong> ` +
        synEntries
          .slice(0, 10)
          .map(([raw, canon]) => `<code>${escapeHtml(raw)}</code> → <code>${escapeHtml(canon)}</code>`)
          .join(" &nbsp;·&nbsp; ");
    } else {
      synBanner.classList.add("hidden");
    }

    const filter = state.skillFilter;
    document.querySelectorAll("#skillFilterPills .pill").forEach((p) => {
      p.classList.toggle("active", p.dataset.skillFilter === filter);
    });

    const cols = [];
    const chipList = (arr, cls) =>
      arr.length
        ? arr
            .map(
              (s) =>
                `<span class="chip ${cls}" title="${escapeHtml(s.category)}">${escapeHtml(s.name)}${
                  s.importance === "preferred" ? ` <span class="skill-imp">(pref)</span>` : ""
                }</span>`
            )
            .join("")
        : `<span style="color:#6B7280;font-size:12px;">None</span>`;

    if (filter === "all" || filter === "matched") {
      cols.push(`
        <div class="skill-col-box">
          <div class="skill-col-title" style="color:#047857;">
            <span>Matched Skills</span>
            <span>${escapeHtml(skillsData.matched_count || 0)}</span>
          </div>
          <div class="chip-wrap">${chipList(skillsData.matched_skills || [], "chip-matched")}</div>
        </div>
      `);
    }
    if (filter === "all" || filter === "missing") {
      cols.push(`
        <div class="skill-col-box">
          <div class="skill-col-title" style="color:#B91C1C;">
            <span>Missing / Skill Gaps</span>
            <span>${escapeHtml(skillsData.missing_count || 0)}</span>
          </div>
          <div class="chip-wrap">${chipList(skillsData.missing_skills || [], "chip-gap")}</div>
        </div>
      `);
    }
    if (filter === "all" || filter === "bonus") {
      cols.push(`
        <div class="skill-col-box">
          <div class="skill-col-title" style="color:#1D4ED8;">
            <span>Bonus Resume Skills</span>
            <span>${escapeHtml(skillsData.bonus_count || 0)}</span>
          </div>
          <div class="chip-wrap">${chipList(skillsData.bonus_skills || [], "chip-primary")}</div>
        </div>
      `);
    }

    const colWrap = document.getElementById("skillColumns");
    colWrap.style.gridTemplateColumns = filter === "all" ? "" : "1fr";
    colWrap.innerHTML = cols.join("");

    const catBars = (skillsData.category_breakdown || [])
      .map(
        (c) => `
        <div class="bk-item">
          <div class="bk-head">
            <span>${escapeHtml(c.category)}</span>
            <span>${escapeHtml(c.matched_count)}/${escapeHtml(c.required_count)} (${escapeHtml(c.coverage_percent)}%)</span>
          </div>
          <div class="progress-track">
            <div class="progress-fill" style="width:${c.coverage_percent}%;background:${scoreColor(c.coverage_percent)};"></div>
          </div>
        </div>
      `
      )
      .join("");
    document.getElementById("categoryCoverageWrap").innerHTML = catBars;
  }

  function renderTfidfPanel(sim) {
    document.getElementById("cosineChip").textContent = `${sim.similarity_percent ?? 0}% cosine`;
    const shared = sim.shared_terms || [];
    const missing = sim.missing_terms || [];
    const maxS = Math.max(0.001, ...shared.map((t) => t.weight));
    const maxM = Math.max(0.001, ...missing.map((t) => t.weight));

    const barRows = (list, maxW, color) =>
      list.length
        ? list
            .slice(0, 7)
            .map(
              (item) => `
              <div class="tfidf-bar-row">
                <span class="tfidf-term" title="${escapeHtml(item.term)}">${escapeHtml(item.term)}</span>
                <div class="progress-track" style="height:7px;">
                  <div class="progress-fill" style="width:${Math.min(100, (item.weight / maxW) * 100).toFixed(1)}%;background:${color};"></div>
                </div>
                <span class="tfidf-val">${escapeHtml(item.weight)}</span>
              </div>
            `
            )
            .join("")
        : `<div style="font-size:12px;color:#6B7280;">None detected.</div>`;

    document.getElementById("tfidfTermsWrap").innerHTML = `
      <div class="tfidf-section-label">Top Shared Weighted Keyphrases</div>
      ${barRows(shared, maxS, "#1D4ED8")}
      <div class="tfidf-section-label" style="margin-top:16px;">Top Missing JD Keyphrases</div>
      ${barRows(missing, maxM, "#DC2626")}
    `;
  }

  function renderAtsPanel(ats) {
    document.getElementById("atsScoreChip").textContent = `${ats.ats_score ?? 0}% ATS`;
    const checks = ats.checks || [];
    document.getElementById("atsChecklistWrap").innerHTML = `
      <div class="ats-check-list">
        ${checks
          .map(
            (c) => `
            <div class="ats-check-row">
              <div class="ats-left">
                <span class="ats-icon ${c.passed ? "pass" : "fail"}">${c.passed ? "✓" : "!"}</span>
                <span>${escapeHtml(c.label)}</span>
              </div>
              <span class="ats-detail">${escapeHtml(c.detail)}</span>
            </div>
          `
          )
          .join("")}
      </div>
    `;
  }

  function renderStarHeatmap(ats) {
    const sum = ats.bullet_summary || {};
    document.getElementById("starSummaryPills").innerHTML = `
      <span class="chip chip-matched">Strong: ${escapeHtml(sum.strong || 0)}</span>
      <span class="chip chip-partial">Moderate: ${escapeHtml(sum.moderate || 0)}</span>
      <span class="chip chip-gap">Weak: ${escapeHtml(sum.weak || 0)}</span>
      <span class="chip chip-primary">Quantified: ${escapeHtml(sum.quantified_percent || 0)}%</span>
    `;

    const bullets = ats.bullets || [];
    if (!bullets.length) {
      document.getElementById("starHeatmapList").innerHTML =
        `<div class="empty-sub">No experience bullet points detected. Use "- " or "• " bullets in your resume text for deeper STAR scoring.</div>`;
      return;
    }

    document.getElementById("starHeatmapList").innerHTML = bullets
      .map((b) => {
        const badgeCls = b.tier === "strong" ? "chip-matched" : b.tier === "moderate" ? "chip-partial" : "chip-gap";
        const tags = [];
        if (b.action_verb) tags.push(`<span class="chip chip-matched">Verb: ${escapeHtml(b.action_verb)}</span>`);
        if (b.weak_phrase) tags.push(`<span class="chip chip-gap">Weak: "${escapeHtml(b.weak_phrase)}"</span>`);
        if (b.metrics?.length) {
          tags.push(`<span class="chip chip-primary">Metrics: ${escapeHtml(b.metrics.join(", "))}</span>`);
        } else {
          tags.push(`<span class="chip chip-neutral">No metric</span>`);
        }
        tags.push(`<span class="chip chip-neutral">${escapeHtml(b.word_count)} words</span>`);

        return `
          <div class="star-item ${escapeHtml(b.tier)}">
            <div class="star-top">
              <div class="star-text">${escapeHtml(b.text)}</div>
              <span class="chip ${badgeCls} star-score-pill">${escapeHtml(b.score)}/100</span>
            </div>
            <div class="star-tags">${tags.join("")}</div>
            <div class="star-tip"><strong>Coach Tip:</strong> ${escapeHtml(b.tip)}</div>
          </div>
        `;
      })
      .join("");
  }

  function renderRoadmap(items) {
    const totalHours = items.reduce((acc, it) => acc + (Number(it.estimated_hours) || 0), 0);
    document.getElementById("roadmapHoursChip").textContent = `${totalHours} hrs estimated`;

    const wrap = document.getElementById("roadmapList");
    if (!items.length) {
      wrap.innerHTML = `<div class="empty-sub" style="grid-column:1/-1;text-align:center;padding:18px;">No skill gaps to close — this candidate covers every extracted requirement in the JD!</div>`;
      return;
    }

    wrap.innerHTML = items
      .map((it) => {
        const priCls = it.priority === "Critical" ? "chip-gap" : it.priority === "High" ? "chip-partial" : "chip-primary";
        return `
          <div class="roadmap-card">
            <div class="roadmap-head">
              <div class="roadmap-skill">${escapeHtml(it.step)}. ${escapeHtml(it.skill)}</div>
              <span class="chip ${priCls}">${escapeHtml(it.priority)}</span>
            </div>
            <div class="roadmap-meta">${escapeHtml(it.category)} · ${escapeHtml(it.difficulty)} · ~${escapeHtml(it.estimated_hours)} hrs</div>
            <div class="roadmap-action">${escapeHtml(it.action_plan)}</div>
          </div>
        `;
      })
      .join("");
  }

  async function openSavedAnalysis(id) {
    try {
      const record = await api(`/api/analyses/${id}`);
      if (!record.result) {
        toast("Saved analysis payload missing.", "error");
        return;
      }
      state.currentAnalysis = record.result;
      state.skillFilter = "all";
      switchTab("analyzer");
      renderAnalysisResult(record.result);
      toast(`Loaded analysis #${id}`, "info");
    } catch (err) {
      toast(`Could not load analysis: ${err.message}`, "error");
    }
  }

  // ---------------- Batch Candidate Ranker ----------------

  function populateRankerSelect() {
    const sel = document.getElementById("rankJobSelect");
    const prev = sel.value;
    sel.innerHTML = state.jobs
      .map((j) => `<option value="${escapeHtml(j.id)}">${escapeHtml(j.title)} — ${escapeHtml(j.company || "")}</option>`)
      .join("");
    if (prev && state.jobs.some((j) => String(j.id) === prev)) {
      sel.value = prev;
    }
  }

  async function runBatchRank(overrideJobId = null) {
    const sel = document.getElementById("rankJobSelect");
    if (overrideJobId) sel.value = String(overrideJobId);
    const jobId = sel.value;
    if (!jobId) {
      toast("Add a job description first.", "error");
      return;
    }
    try {
      const data = await api(`/api/rank/${jobId}`);
      renderRanker(data);
    } catch (err) {
      toast(`Ranking failed: ${err.message}`, "error");
    }
  }

  function renderRanker(data) {
    const list = data.leaderboard || [];
    document.getElementById("rankKpis").innerHTML = `
      <div class="kpi-card accent-emerald">
        <div class="kpi-label">Top Candidate</div>
        <div class="kpi-value" style="font-size:20px;">${escapeHtml(data.top_candidate || "—")}</div>
        <div class="kpi-note">${list[0] ? `${escapeHtml(list[0].composite_score)}% match` : "No candidates"}</div>
      </div>
      <div class="kpi-card accent-primary">
        <div class="kpi-label">Candidates Ranked</div>
        <div class="kpi-value">${escapeHtml(data.candidate_count)}</div>
        <div class="kpi-note">Using shared corpus IDF</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Cohort Average</div>
        <div class="kpi-value">${escapeHtml(data.avg_score)}%</div>
        <div class="kpi-note">${escapeHtml(data.job_title)}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Strong Fits (&ge;76%)</div>
        <div class="kpi-value">${escapeHtml(list.filter((r) => r.composite_score >= 76).length)}</div>
        <div class="kpi-note">Interview-ready tier</div>
      </div>
    `;

    // Stacked comparison SVG bars (weighted contribution totaling composite_score)
    const chartEl = document.getElementById("rankComparisonChart");
    const rowH = 38;
    const width = 920;
    const labelW = 190;
    const rightPad = 76;
    const barW = width - labelW - rightPad;
    const height = Math.max(120, list.length * rowH + 44);

    const legend = `
      <g transform="translate(${labelW}, 14)">
        <rect x="0" y="0" width="10" height="10" rx="2" fill="#059669"/><text x="15" y="9" font-size="11" fill="#4B5563">Skills (42%)</text>
        <rect x="96" y="0" width="10" height="10" rx="2" fill="#1D4ED8"/><text x="111" y="9" font-size="11" fill="#4B5563">TF-IDF (28%)</text>
        <rect x="198" y="0" width="10" height="10" rx="2" fill="#0284C7"/><text x="213" y="9" font-size="11" fill="#4B5563">ATS (18%)</text>
        <rect x="282" y="0" width="10" height="10" rx="2" fill="#D97706"/><text x="297" y="9" font-size="11" fill="#4B5563">STAR (12%)</text>
      </g>
    `;

    const svgRows = list
      .map((r, i) => {
        const y = 34 + i * rowH;
        const bk = r.breakdown || {};
        const segSkill = (bk.skill_coverage * 0.42 / 100) * barW;
        const segTfidf = (bk.tfidf_similarity * 0.28 / 100) * barW;
        const segAts = (bk.ats_readiness * 0.18 / 100) * barW;
        const segStar = (bk.star_impact * 0.12 / 100) * barW;
        const x1 = labelW;
        const x2 = x1 + segSkill;
        const x3 = x2 + segTfidf;
        const x4 = x3 + segAts;
        return `
          <g>
            <text x="${labelW - 12}" y="${y + 17}" text-anchor="end" font-size="12.5" font-weight="600" fill="#111827">#${escapeHtml(r.rank)} ${escapeHtml(r.candidate_name)}</text>
            <rect x="${labelW}" y="${y + 4}" width="${barW}" height="18" rx="6" fill="#F4F2EC" />
            <rect x="${x1}" y="${y + 4}" width="${Math.max(0, segSkill)}" height="18" fill="#059669" rx="3"><title>Skill contribution: ${(bk.skill_coverage * 0.42).toFixed(1)}</title></rect>
            <rect x="${x2}" y="${y + 4}" width="${Math.max(0, segTfidf)}" height="18" fill="#1D4ED8"><title>TF-IDF contribution: ${(bk.tfidf_similarity * 0.28).toFixed(1)}</title></rect>
            <rect x="${x3}" y="${y + 4}" width="${Math.max(0, segAts)}" height="18" fill="#0284C7"><title>ATS contribution: ${(bk.ats_readiness * 0.18).toFixed(1)}</title></rect>
            <rect x="${x4}" y="${y + 4}" width="${Math.max(0, segStar)}" height="18" fill="#D97706" rx="3"><title>STAR contribution: ${(bk.star_impact * 0.12).toFixed(1)}</title></rect>
            <text x="${labelW + barW + 10}" y="${y + 17}" font-family="ui-monospace, monospace" font-size="12.5" font-weight="700" fill="${scoreColor(r.composite_score)}">${escapeHtml(r.composite_score)}%</text>
          </g>
        `;
      })
      .join("");

    chartEl.innerHTML = list.length
      ? `<svg viewBox="0 0 ${width} ${height}" width="100%" height="${height}" role="img" aria-label="Candidate weighted score comparison chart">${legend}${svgRows}</svg>`
      : `<div class="empty-sub">No resumes found in library.</div>`;

    const tbody = document.getElementById("rankTableBody");
    tbody.innerHTML = list
      .map(
        (r) => `
        <tr>
          <td><span class="rank-num ${r.rank === 1 ? "top-1" : r.rank === 2 ? "top-2" : ""}">${escapeHtml(r.rank)}</span></td>
          <td>
            <strong>${escapeHtml(r.candidate_name)}</strong>
            <div style="font-size:11.5px;color:#6B7280;">${escapeHtml(r.target_role || "")} · ${escapeHtml(r.experience_years)} yrs</div>
          </td>
          <td>
            <div class="score-mono" style="color:${scoreColor(r.composite_score)};">${escapeHtml(r.composite_score)}%</div>
            <span class="tier-badge ${tierClass(r.match_tier)}" style="margin-top:3px;">${escapeHtml(r.match_tier)}</span>
          </td>
          <td class="score-mono">${escapeHtml(r.breakdown.skill_coverage)}%<div style="font-size:10.5px;color:#6B7280;font-weight:400;">${escapeHtml(r.matched_count)}/${escapeHtml(r.total_jd_skills)}</div></td>
          <td class="score-mono">${escapeHtml(r.breakdown.tfidf_similarity)}%</td>
          <td class="score-mono">${escapeHtml(r.breakdown.ats_readiness)}%</td>
          <td class="score-mono">${escapeHtml(r.breakdown.star_impact)}%</td>
          <td><div class="chip-wrap">${(r.top_gaps || []).map((g) => `<span class="chip chip-gap">${escapeHtml(g)}</span>`).join("") || `<span class="chip chip-matched">Zero gaps</span>`}</div></td>
          <td class="no-print"><button class="btn btn-outline btn-sm" type="button" data-inspect-pair="${escapeHtml(r.resume_id)}:${escapeHtml(data.job_id)}">Inspect</button></td>
        </tr>
      `
      )
      .join("");
  }

  // ---------------- Jobs & Resumes CRUD ----------------

  function renderJobsGrid() {
    const grid = document.getElementById("jobsGrid");
    if (!state.jobs.length) {
      grid.innerHTML = `<div class="empty-card" style="grid-column:1/-1;"><div class="empty-title">No job descriptions yet</div><p class="empty-sub">Click "+ Add Job Description" to create your first role.</p></div>`;
      return;
    }
    grid.innerHTML = state.jobs
      .map(
        (j) => `
        <article class="entity-card">
          <div class="entity-top">
            <div>
              <h3 class="entity-title">${escapeHtml(j.title)}</h3>
              <div class="entity-meta">${escapeHtml(j.company || "Company")} · ${escapeHtml(j.location || "Flexible")} ${j.salary_range ? `· ${escapeHtml(j.salary_range)}` : ""}</div>
            </div>
            <span class="chip chip-primary">${escapeHtml(j.skills.length)} skills</span>
          </div>
          <div class="entity-preview">${escapeHtml(j.description)}</div>
          <div class="chip-wrap">
            ${j.skills.slice(0, 8).map((s) => `<span class="chip chip-neutral">${escapeHtml(s)}</span>`).join("")}
            ${j.skills.length > 8 ? `<span class="chip chip-neutral">+${j.skills.length - 8} more</span>` : ""}
          </div>
          <div class="entity-actions no-print">
            <button class="btn btn-primary btn-sm" type="button" data-rank-job="${escapeHtml(j.id)}">Rank Candidates</button>
            <button class="btn btn-outline btn-sm" type="button" data-edit-job="${escapeHtml(j.id)}">Edit</button>
            <button class="btn btn-danger btn-sm" type="button" data-delete-job="${escapeHtml(j.id)}">Delete</button>
          </div>
        </article>
      `
      )
      .join("");
  }

  function renderResumesGrid() {
    const grid = document.getElementById("resumesGrid");
    if (!state.resumes.length) {
      grid.innerHTML = `<div class="empty-card" style="grid-column:1/-1;"><div class="empty-title">No resumes yet</div><p class="empty-sub">Click "+ Add Candidate Resume" to build your talent library.</p></div>`;
      return;
    }
    grid.innerHTML = state.resumes
      .map(
        (r) => `
        <article class="entity-card">
          <div class="entity-top">
            <div>
              <h3 class="entity-title">${escapeHtml(r.candidate_name)}</h3>
              <div class="entity-meta">${escapeHtml(r.target_role || "Candidate")} · ${escapeHtml(r.experience_years)} yrs · ${escapeHtml(r.word_count)} words</div>
            </div>
            <span class="chip chip-matched">${escapeHtml(r.skills.length)} skills</span>
          </div>
          <div class="entity-preview">${escapeHtml(r.content)}</div>
          <div class="chip-wrap">
            ${r.skills.slice(0, 8).map((s) => `<span class="chip chip-neutral">${escapeHtml(s)}</span>`).join("")}
            ${r.skills.length > 8 ? `<span class="chip chip-neutral">+${r.skills.length - 8} more</span>` : ""}
          </div>
          <div class="entity-actions no-print">
            <button class="btn btn-primary btn-sm" type="button" data-analyze-resume="${escapeHtml(r.id)}">Analyze</button>
            <button class="btn btn-outline btn-sm" type="button" data-edit-resume="${escapeHtml(r.id)}">Edit</button>
            <button class="btn btn-danger btn-sm" type="button" data-delete-resume="${escapeHtml(r.id)}">Delete</button>
          </div>
        </article>
      `
      )
      .join("");
  }

  function openModal(id) {
    document.getElementById(id).classList.remove("hidden");
  }
  function closeModal(id) {
    document.getElementById(id).classList.add("hidden");
  }

  function openJobModal(job = null) {
    document.getElementById("jobModalTitle").textContent = job ? "Edit Job Description" : "Add Job Description";
    document.getElementById("jobFormId").value = job ? job.id : "";
    document.getElementById("jobTitleInput").value = job ? job.title : "";
    document.getElementById("jobCompanyInput").value = job ? job.company : "";
    document.getElementById("jobLocationInput").value = job ? job.location : "";
    document.getElementById("jobExpInput").value = job ? job.experience_level : "";
    document.getElementById("jobSalaryInput").value = job ? job.salary_range : "";
    document.getElementById("jobDeptInput").value = job ? job.department : "";
    document.getElementById("jobDescInput").value = job ? job.description : "";
    openModal("jobModal");
  }

  function openResumeModal(res = null) {
    document.getElementById("resumeModalTitle").textContent = res ? "Edit Candidate Resume" : "Add Candidate Resume";
    document.getElementById("resumeFormId").value = res ? res.id : "";
    document.getElementById("resumeNameInput").value = res ? res.candidate_name : "";
    document.getElementById("resumeEmailInput").value = res ? res.email : "";
    document.getElementById("resumeRoleInput").value = res ? res.target_role : "";
    document.getElementById("resumeExpInput").value = res ? res.experience_years : 2;
    document.getElementById("resumeLocationInput").value = res ? res.location : "";
    document.getElementById("resumeContentInput").value = res ? res.content : "";
    openModal("resumeModal");
  }

  // ---------------- History & Taxonomy ----------------

  async function loadHistoryAndTaxonomy() {
    try {
      const [hist, tax] = await Promise.all([
        api("/api/analyses"),
        state.taxonomy ? Promise.resolve(state.taxonomy) : api("/api/taxonomy"),
      ]);
      state.analyses = hist.analyses || [];
      state.taxonomy = tax;
      renderHistoryTable();
      renderTaxonomy(tax);
    } catch (err) {
      toast(`Failed to load history: ${err.message}`, "error");
    }
  }

  function renderHistoryTable() {
    const query = (document.getElementById("historySearch").value || "").trim().toLowerCase();
    const filtered = state.analyses.filter(
      (r) =>
        !query ||
        String(r.candidate_name).toLowerCase().includes(query) ||
        String(r.job_title).toLowerCase().includes(query) ||
        String(r.match_tier).toLowerCase().includes(query)
    );
    const tbody = document.getElementById("historyTableBody");
    if (!filtered.length) {
      tbody.innerHTML = `<tr><td colspan="11" style="text-align:center;color:#6B7280;padding:24px;">No matching evaluation records.</td></tr>`;
      return;
    }
    tbody.innerHTML = filtered
      .map(
        (r) => `
        <tr>
          <td class="score-mono">#${escapeHtml(r.id)}</td>
          <td><strong>${escapeHtml(r.candidate_name)}</strong></td>
          <td>${escapeHtml(r.job_title)}</td>
          <td><span class="score-mono" style="color:${scoreColor(r.composite_score)};">${escapeHtml(r.composite_score)}%</span></td>
          <td class="score-mono">${escapeHtml(r.skill_coverage)}%</td>
          <td class="score-mono">${escapeHtml(r.tfidf_similarity)}%</td>
          <td class="score-mono">${escapeHtml(r.ats_score)}%</td>
          <td class="score-mono">${escapeHtml(r.star_score)}%</td>
          <td><span class="tier-badge ${tierClass(r.match_tier)}">${escapeHtml(r.match_tier)}</span></td>
          <td style="font-size:11.5px;color:#6B7280;white-space:nowrap;">${escapeHtml(r.created_at)}</td>
          <td class="no-print" style="white-space:nowrap;">
            <button class="btn btn-outline btn-sm" type="button" data-open-analysis="${escapeHtml(r.id)}">Open</button>
            <button class="btn btn-danger btn-sm" type="button" data-delete-analysis="${escapeHtml(r.id)}">Delete</button>
          </td>
        </tr>
      `
      )
      .join("");
  }

  function renderTaxonomy(tax) {
    document.getElementById("taxonomyTotalChip").textContent =
      `${tax.total_skills} skills · ${tax.total_synonyms} synonyms`;
    document.getElementById("taxonomySubtitle").textContent =
      `${tax.category_count} curated categories with regex boundary matching and alias normalization`;

    document.getElementById("taxonomyGrid").innerHTML = (tax.categories || [])
      .map(
        (cat) => `
        <div class="taxonomy-card">
          <div class="taxonomy-head">
            <span>${escapeHtml(cat.name)}</span>
            <span class="chip chip-neutral">${escapeHtml(cat.count)}</span>
          </div>
          <div class="chip-wrap">
            ${cat.skills.map((s) => `<span class="chip chip-primary">${escapeHtml(s)}</span>`).join("")}
          </div>
        </div>
      `
      )
      .join("");
  }

  // ---------------- Event Binding ----------------

  function bindEvents() {
    // Sidebar nav
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    document.getElementById("menuToggle").addEventListener("click", () => {
      document.getElementById("sidebar").classList.toggle("open");
    });

    document.getElementById("btnQuickAnalyze").addEventListener("click", () => switchTab("analyzer"));
    document.getElementById("btnViewAllHistory").addEventListener("click", () => switchTab("history"));
    document.getElementById("btnQuickPrint").addEventListener("click", () => window.print());
    document.getElementById("btnPrintAnalysis").addEventListener("click", () => window.print());

    const downloadCsv = () => {
      window.location.href = "/api/export/csv";
    };
    document.getElementById("btnExportCsvSidebar").addEventListener("click", downloadCsv);
    document.getElementById("btnExportCsvHistory").addEventListener("click", downloadCsv);

    // Analyzer
    document.getElementById("selectResume").addEventListener("change", syncResumeSelection);
    document.getElementById("selectJob").addEventListener("change", syncJobSelection);
    document.getElementById("btnRunAnalysis").addEventListener("click", runAnalysis);
    document.getElementById("btnClearAnalyzer").addEventListener("click", () => {
      document.getElementById("selectResume").value = "";
      document.getElementById("selectJob").value = "";
      document.getElementById("inputCandidateName").value = "";
      document.getElementById("inputJobTitle").value = "";
      document.getElementById("inputResumeText").value = "";
      document.getElementById("inputJobText").value = "";
      document.getElementById("analysisResults").classList.add("hidden");
      document.getElementById("analysisEmptyState").classList.remove("hidden");
    });

    document.getElementById("btnExportResultJson").addEventListener("click", () => {
      if (!state.currentAnalysis) return;
      const blob = new Blob([JSON.stringify(state.currentAnalysis, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `resumelens_report_${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
    });

    document.getElementById("skillFilterPills").addEventListener("click", (e) => {
      const btn = e.target.closest("[data-skill-filter]");
      if (!btn || !state.currentAnalysis) return;
      state.skillFilter = btn.dataset.skillFilter;
      renderSkillMatrix(state.currentAnalysis.skills || {});
    });

    // Ranker
    document.getElementById("btnRunRanker").addEventListener("click", () => runBatchRank());
    document.getElementById("rankJobSelect").addEventListener("change", () => runBatchRank());

    // Modals & Forms
    document.getElementById("btnAddJob").addEventListener("click", () => openJobModal(null));
    document.getElementById("btnAddResume").addEventListener("click", () => openResumeModal(null));

    document.querySelectorAll("[data-close]").forEach((el) => {
      el.addEventListener("click", () => closeModal(el.dataset.close));
    });
    document.querySelectorAll(".modal-backdrop").forEach((bd) => {
      bd.addEventListener("click", (e) => {
        if (e.target === bd) closeModal(bd.id);
      });
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeModal("jobModal");
        closeModal("resumeModal");
      }
    });

    document.getElementById("jobForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const id = document.getElementById("jobFormId").value;
      const payload = {
        title: document.getElementById("jobTitleInput").value,
        company: document.getElementById("jobCompanyInput").value,
        location: document.getElementById("jobLocationInput").value,
        experience_level: document.getElementById("jobExpInput").value,
        salary_range: document.getElementById("jobSalaryInput").value,
        department: document.getElementById("jobDeptInput").value,
        description: document.getElementById("jobDescInput").value,
      };
      try {
        if (id) {
          await api(`/api/jobs/${id}`, { method: "PUT", body: JSON.stringify(payload) });
          toast("Job description updated.", "success");
        } else {
          await api("/api/jobs", { method: "POST", body: JSON.stringify(payload) });
          toast("Job description added.", "success");
        }
        closeModal("jobModal");
        await refreshLibraries();
      } catch (err) {
        toast(err.message, "error");
      }
    });

    document.getElementById("resumeForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const id = document.getElementById("resumeFormId").value;
      const payload = {
        candidate_name: document.getElementById("resumeNameInput").value,
        email: document.getElementById("resumeEmailInput").value,
        target_role: document.getElementById("resumeRoleInput").value,
        experience_years: Number(document.getElementById("resumeExpInput").value || 0),
        location: document.getElementById("resumeLocationInput").value,
        content: document.getElementById("resumeContentInput").value,
      };
      try {
        if (id) {
          await api(`/api/resumes/${id}`, { method: "PUT", body: JSON.stringify(payload) });
          toast("Candidate resume updated.", "success");
        } else {
          await api("/api/resumes", { method: "POST", body: JSON.stringify(payload) });
          toast("Candidate resume added.", "success");
        }
        closeModal("resumeModal");
        await refreshLibraries();
      } catch (err) {
        toast(err.message, "error");
      }
    });

    document.getElementById("historySearch").addEventListener("input", renderHistoryTable);

    // Delegated Actions across dynamically rendered cards & tables
    document.body.addEventListener("click", async (e) => {
      const openBtn = e.target.closest("[data-open-analysis]");
      if (openBtn) {
        openSavedAnalysis(Number(openBtn.dataset.openAnalysis));
        return;
      }

      const jumpRank = e.target.closest("[data-jump-rank], [data-rank-job]");
      if (jumpRank) {
        const jid = jumpRank.dataset.jumpRank || jumpRank.dataset.rankJob;
        switchTab("ranker");
        runBatchRank(Number(jid));
        return;
      }

      const inspectPair = e.target.closest("[data-inspect-pair]");
      if (inspectPair) {
        const [rid, jid] = inspectPair.dataset.inspectPair.split(":");
        switchTab("analyzer");
        document.getElementById("selectResume").value = rid;
        document.getElementById("selectJob").value = jid;
        syncResumeSelection();
        syncJobSelection();
        runAnalysis();
        return;
      }

      const analyzeRes = e.target.closest("[data-analyze-resume]");
      if (analyzeRes) {
        switchTab("analyzer");
        document.getElementById("selectResume").value = analyzeRes.dataset.analyzeResume;
        syncResumeSelection();
        if (state.jobs.length && !document.getElementById("selectJob").value) {
          document.getElementById("selectJob").value = String(state.jobs[0].id);
          syncJobSelection();
        }
        return;
      }

      const editJob = e.target.closest("[data-edit-job]");
      if (editJob) {
        const rec = state.jobs.find((j) => j.id === Number(editJob.dataset.editJob));
        if (rec) openJobModal(rec);
        return;
      }

      const delJob = e.target.closest("[data-delete-job]");
      if (delJob) {
        const id = Number(delJob.dataset.deleteJob);
        if (!confirm("Delete this job description?")) return;
        try {
          await api(`/api/jobs/${id}`, { method: "DELETE" });
          toast("Job description deleted.", "success");
          await refreshLibraries();
        } catch (err) {
          toast(err.message, "error");
        }
        return;
      }

      const editRes = e.target.closest("[data-edit-resume]");
      if (editRes) {
        const rec = state.resumes.find((r) => r.id === Number(editRes.dataset.editResume));
        if (rec) openResumeModal(rec);
        return;
      }

      const delRes = e.target.closest("[data-delete-resume]");
      if (delRes) {
        const id = Number(delRes.dataset.deleteResume);
        if (!confirm("Delete this candidate resume?")) return;
        try {
          await api(`/api/resumes/${id}`, { method: "DELETE" });
          toast("Candidate resume deleted.", "success");
          await refreshLibraries();
        } catch (err) {
          toast(err.message, "error");
        }
        return;
      }

      const delAnalysis = e.target.closest("[data-delete-analysis]");
      if (delAnalysis) {
        const id = Number(delAnalysis.dataset.deleteAnalysis);
        if (!confirm(`Delete saved analysis #${id}?`)) return;
        try {
          await api(`/api/analyses/${id}`, { method: "DELETE" });
          toast("Analysis deleted.", "success");
          loadHistoryAndTaxonomy();
        } catch (err) {
          toast(err.message, "error");
        }
      }
    });
  }

  // ---------------- Bootstrap ----------------

  async function init() {
    bindEvents();
    try {
      await refreshLibraries();
      await loadDashboard();
    } catch (err) {
      toast(`Initialization error: ${err.message}`, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
