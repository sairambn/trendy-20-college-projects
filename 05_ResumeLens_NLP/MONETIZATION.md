# MONETIZATION.md — ResumeLens NLP

**Project Niche:** Natural Language Processing / CareerTech / AI-ML  
**Target Academic Buyers:** B.Tech (CSE, AI&DS, IT), MCA, M.Tech, MBA (HR & Analytics)  
**Commercial Buyers:** College Placement Cells, Career Coaching Institutes, Boutique Staffing Agencies

---

## 1. Project Centre Student Pricing Tiers

| Tier | Suggested Price | What's Included | Ideal Buyer |
| :--- | :---: | :--- | :--- |
| **Standard Edition** | **₹9,000** | Complete source code (`app/`, `static/`, `tests/`), SQLite seeded database, Windows/Linux launchers, `README.md` | Solo student needing a clean, working NLP demo |
| **Pro Viva Edition** *(Recommended)* | **₹11,500** | Everything in Standard + formatted `PROJECT_REPORT.md`, 15 Viva Q&As, mathematical derivation sheet, custom student college cover page & walkthrough session | Final-year team (2–4 students) targeting top internal/external viva grades |
| **Enterprise / Extended Edition** | **₹14,000** | Everything in Pro + custom skill taxonomy expansion (e.g., Mechanical/ECE/Healthcare/Finance), PDF resume uploader integration guide, Docker deployment setup, 30-day Q&A support | Interdisciplinary team, hackathon pitch, or portfolio launch |

---

## 2. Commercialization & SaaS Expansion Paths

Because **ResumeLens NLP** has **zero paid LLM API bills** and runs smoothly on a single low-cost container, gross margins remain above **85–90%**.

### A. Campus Placement Cell License (B2B EdTech)
- **Pricing:** ₹25,000 – ₹75,000 / college / year (unlimited students).
- **Value Proposition:** Placement officers batch-rank 300–1,000 final-year student resumes against visiting recruiters' JDs before mock drives, automatically emailing skill-gap roadmaps to students.
- **Zero Data Leakage:** Self-hosted / offline-capable SQLite deployment protects student PII without sending resumes to third-party cloud LLMs.

### B. Career Coaching & Resume Review Micro-SaaS (B2C)
- **Freemium:** 2 free Resume–JD analyses/month.
- **Student Pass:** ₹199 / month (unlimited scans, STAR bullet coaching, CSV/PDF reports).
- **Job-Seeker Pro:** ₹499 / 3 months (custom JD library, upskilling tracker, historical score delta).

### C. Boutique Recruitment Agency Tool (B2B SaaS)
- **Pricing:** ₹1,499 – ₹3,999 / recruiter / month.
- **Value Proposition:** Explainable, deterministic scoring eliminates "black-box AI bias" complaints — recruiters can inspect exact TF-IDF terms, matched/missing skills, and quantified bullet evidence.

---

## 3. Unit Economics (Micro-SaaS Scenario)

| Cost Item | Monthly Cost (INR) | Notes |
| :--- | :---: | :--- |
| VPS Hosting (2 vCPU, 2 GB RAM) | ₹450 – ₹800 | Handles thousands of stdlib NLP scans/hour |
| Domain + SSL | ₹100 | Amortized annual `.in` / `.com` domain |
| Third-Party LLM API | **₹0** | Pure deterministic Python NLP engine |
| Payment Gateway (Razorpay ~2%) | Variable | Charged only on revenue |

**Break-even:** Just **3–5 Student Pass subscribers** or **1 Project Centre sale** covers an entire year of infrastructure.

---

## 4. Go-To-Market Playbook

1. **Academic Showcase:** Record a 90-second screen demo showing the animated radial score ring, STAR bullet heatmap, and batch candidate leaderboard.
2. **Placement Cell Pilot:** Offer 1 free mock-drive audit for a department of 60 students; convert using the generated top-skill-gap report to design targeted placement bootcamps.
3. **Niche Packs:** Swap `SKILL_TAXONOMY` to create vertical editions:
   - *ResumeLens FinTech* (CFA/CPA/Excel/Valuation/SQL)
   - *ResumeLens Core Eng* (AutoCAD/SOLIDWORKS/MATLAB/PLC/VLSI)
   - *ResumeLens Healthcare* (HL7/FHIR/EMR/Clinical Research)
4. **Portfolio Differentiation:** Host on Docker + Render/Fly/Railway as a live interactive case study demonstrating real Information Retrieval math without wrapping an OpenAI prompt.
