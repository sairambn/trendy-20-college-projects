"""SQLite persistence layer for ResumeLens NLP.

Seeds 4 realistic Job Descriptions, 6 rich candidate resumes, and
initial computed match analyses on first boot using the real NLP engine.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.engine import analyze_resume_against_jd, extract_skills

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "resumelens.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Realistic Seed Data (4 Job Descriptions + 6 Candidate Resumes)
# ---------------------------------------------------------------------------

SEED_JOBS: list[dict[str, Any]] = [
    {
        "title": "Senior Full-Stack Engineer",
        "company": "FinPulse Technologies",
        "location": "Bengaluru / Hybrid",
        "department": "Platform Engineering",
        "experience_level": "3–6 years",
        "salary_range": "₹18L – ₹28L",
        "description": """About the Role:
We are building real-time payment analytics and merchant reconciliation dashboards serving 120,000+ SMEs across India.

Responsibilities:
- Architect and ship responsive web applications using React, Next.js, TypeScript, and Tailwind CSS.
- Design high-throughput backend microservices and REST APIs using Node.js, Express.js, or Python FastAPI.
- Optimize PostgreSQL schemas, database indexing, and Redis caching layers for sub-100ms API latency.
- Containerize workloads with Docker and deploy on AWS with Kubernetes, Terraform, and GitHub Actions CI/CD pipelines.
- Collaborate with product and security teams on OAuth, JWT authentication, OWASP hardening, and code reviews.

Required Qualifications:
- Strong proficiency in JavaScript, TypeScript, Python, SQL, HTML, and CSS.
- Hands-on experience with React, Next.js, Node.js, REST APIs, PostgreSQL, and Redis.
- Experience with Docker, Kubernetes, AWS, Git, CI/CD, and automated testing (Jest or Pytest).
- Solid problem solving, agile, scrum, and cross-functional leadership skills.

Preferred / Nice to Have:
- Experience with GraphQL, Apache Kafka, Prometheus, Grafana, and Sentry observability.
- Exposure to Terraform, Stripe payments integration, and microservices load balancing.""",
    },
    {
        "title": "Data Scientist — Applied NLP & ML",
        "company": "InsightGrid AI",
        "location": "Hyderabad / Remote",
        "department": "AI Research & Products",
        "experience_level": "2–5 years",
        "salary_range": "₹16L – ₹26L",
        "description": """About the Role:
Join our Applied AI team designing document intelligence, semantic search, and customer-feedback analytics products.

Responsibilities:
- Build end-to-end NLP pipelines for text classification, sentiment analysis, topic modeling, and embeddings.
- Develop RAG workflows using Large Language Models (LLMs), HuggingFace, LangChain, and vector databases (FAISS or Pinecone).
- Perform feature engineering, statistical modeling, hypothesis testing, and A/B testing on large datasets.
- Productionize models via FastAPI, Docker, and MLOps pipelines with drift monitoring and model deployment.
- Present actionable insights to stakeholders using data visualization, Tableau, or Power BI.

Required Qualifications:
- Strong command of Python, SQL, Pandas, NumPy, Scikit-learn, and PyTorch.
- Proven experience in Machine Learning, Deep Learning, Natural Language Processing, spaCy or NLTK.
- Hands-on knowledge of Large Language Models, Generative AI, RAG, embeddings, and PostgreSQL or BigQuery.
- Strong communication, critical thinking, and stakeholder management skills.

Preferred / Nice to Have:
- Experience with Apache Spark, Airflow, dbt, Snowflake, Databricks, and AWS or GCP.
- Familiarity with Kubernetes, MLflow/MLOps, and prompt engineering evaluation harnesses.""",
    },
    {
        "title": "Cybersecurity Analyst (SOC & AppSec)",
        "company": "KavachCloud Security",
        "location": "Pune / Hybrid",
        "department": "Security Operations",
        "experience_level": "2–4 years",
        "salary_range": "₹12L – ₹20L",
        "description": """About the Role:
Protect multi-tenant cloud infrastructure, SaaS APIs, and enterprise customer data through proactive monitoring and security testing.

Responsibilities:
- Monitor and triage alerts inside SIEM platforms (Splunk or ELK Stack), conduct threat hunting, and lead incident response.
- Execute web and API vulnerability assessments, penetration testing, and OWASP Top 10 remediation using Burp Suite and Nmap.
- Perform network packet analysis with Wireshark, manage IDS/IPS rules, and harden Linux servers and firewalls.
- Partner with DevOps engineers to embed DevSecOps, SAST, DAST, and IAM zero trust policies in CI/CD pipelines.
- Support compliance audits covering ISO 27001, SOC 2, NIST frameworks, and GDPR readiness.

Required Qualifications:
- Hands-on knowledge of Cybersecurity, SIEM, Splunk, Incident Response, Vulnerability Assessment, and SOC Operations.
- Proficiency with OWASP, Burp Suite, Nmap, Wireshark, Linux, Python, and Bash scripting.
- Understanding of Cryptography, SSL/TLS, OAuth, IAM, Firewall configuration, and Zero Trust architecture.
- Clear technical writing, critical thinking, and collaboration under high-pressure incidents.

Preferred / Nice to Have:
- Experience with AWS security, Docker, Kubernetes, Metasploit, Malware Analysis, and Digital Forensics.
- Certifications or audit exposure to ISO 27001, SOC 2, and NIST.""",
    },
    {
        "title": "Product Manager — B2B SaaS Platform",
        "company": "ScaleDesk Systems",
        "location": "Mumbai / Hybrid",
        "department": "Product Management",
        "experience_level": "3–7 years",
        "salary_range": "₹20L – ₹32L",
        "description": """About the Role:
Own the growth, workflow automation, and analytics roadmap for our B2B SaaS suite used by 4,500+ enterprise teams.

Responsibilities:
- Define product strategy, quarterly roadmapping, and OKR targets aligned with ARR growth and retention.
- Conduct structured user research, competitive analysis, and wireframing in Figma to validate new features.
- Partner with engineering, design, and sales through agile scrum sprints, writing crisp PRDs and technical writing specs.
- Drive data-informed decision making using SQL, Google Analytics, Mixpanel, Amplitude, and A/B testing experiments.
- Lead go-to-market launches, pricing strategy adjustments, and executive stakeholder management reviews.

Required Qualifications:
- Proven track record in Product Strategy, Roadmapping, User Research, Agile, Scrum, and KPI Tracking.
- Strong analytical skills with SQL, Excel, Google Analytics or Mixpanel, and Hypothesis Testing.
- Experience with Jira, Confluence, Figma, Wireframing, and Cross-Functional Leadership.
- Exceptional communication, customer empathy, presentation, and stakeholder management skills.

Preferred / Nice to Have:
- Experience with B2B SaaS Pricing Strategy, Go-to-Market execution, Salesforce, HubSpot, and Stripe billing.
- Technical familiarity with REST APIs, Python, Tableau, Power BI, and Generative AI product features.""",
    },
]

SEED_RESUMES: list[dict[str, Any]] = [
    {
        "candidate_name": "Ananya Sharma",
        "email": "ananya.sharma@example.edu",
        "target_role": "Senior Full-Stack Engineer",
        "experience_years": 4.5,
        "location": "Bengaluru, India",
        "content": """Ananya Sharma
ananya.sharma@example.edu | +91 98450 22190 | linkedin.com/in/ananyasharma | github.com/ananyadev | Bengaluru

Professional Summary
Full-Stack Software Engineer with 4.5 years building high-throughput FinTech SaaS platforms using React, TypeScript, Node.js, FastAPI, PostgreSQL, and AWS.

Experience
Software Engineer II — PayNest Systems (2022 – Present)
- Architected a merchant reconciliation dashboard in React, Next.js, TypeScript, and Tailwind CSS serving 85,000+ monthly active users with 99.96% uptime.
- Engineered Node.js, Express.js, and FastAPI microservices plus REST APIs handling 1,400+ req/sec and reduced p95 latency by 42% using Redis caching.
- Optimized PostgreSQL schemas and composite database indexing strategies, cutting slow report queries from 4.8s to 310ms.
- Containerized 14 services with Docker and automated GitHub Actions CI/CD pipelines to AWS EKS (Kubernetes), slashing deployment time by 68%.
- Hardened authentication flows with OAuth2, JWT, and OWASP Top 10 checks, closing 19 high-severity findings with zero production regressions.
- Mentored 4 junior developers across Agile Scrum sprints, Jest and Pytest test coverage improved from 54% to 89%.

Software Engineer — BrightLedger Labs (2020 – 2022)
- Built Stripe webhook billing pipelines and GraphQL reporting endpoints, processing ₹14 Cr+ in annual transactions.
- Integrated Sentry, Prometheus, and Grafana dashboards to detect anomalies 3x faster across production clusters.

Education
B.Tech in Computer Science & Engineering — RV College of Engineering, Bengaluru (2020)

Technical Skills
JavaScript, TypeScript, Python, SQL, HTML, CSS, React, Next.js, Node.js, Express.js, FastAPI, GraphQL, Tailwind CSS, PostgreSQL, Redis, MongoDB, Docker, Kubernetes, AWS, GitHub Actions, CI/CD, Git, Jira, Jest, Pytest, OAuth, JWT, OWASP, Agile, Scrum, Mentoring, Problem Solving

Projects
- Real-Time Ledger Alerting: Built Apache Kafka consumer microservice triggering Slack alerts within 250ms of settlement variance.

Certifications
- AWS Certified Solutions Architect – Associate""",
    },
    {
        "candidate_name": "Rohan Deshmukh",
        "email": "rohan.deshmukh@example.edu",
        "target_role": "Data Scientist — Applied NLP & ML",
        "experience_years": 3.5,
        "location": "Hyderabad, India",
        "content": """Rohan Deshmukh
rohan.deshmukh@example.edu | +91 90001 44512 | linkedin.com/in/rohandeshmukh | github.com/rohan-nlp | Hyderabad

Summary
Applied NLP & Machine Learning Data Scientist with 3.5 years deploying semantic search, RAG systems, and predictive models into production.

Experience
Data Scientist — LexiMind Analytics (2022 – Present)
- Engineered an enterprise RAG document Q&A pipeline using Python, LangChain, HuggingFace transformers, embeddings, and FAISS vector databases, improving retrieval precision by 34%.
- Trained and deployed PyTorch text classification and sentiment analysis models across 2.4M support tickets, cutting manual triage time by 58%.
- Built FastAPI inference services containerized with Docker and deployed on AWS with automated MLOps drift monitoring, maintaining 180ms median latency.
- Designed hypothesis testing and A/B testing frameworks that raised customer retention by 7.2% across ₹9 Cr+ ARR cohorts.
- Automated feature engineering and ETL pipelines using SQL, Pandas, NumPy, Scikit-learn, and Airflow into PostgreSQL and BigQuery.
- Presented model performance and topic modeling insights to VP stakeholders via Tableau and data visualization dashboards.

Associate ML Engineer — DataCraft Studios (2021 – 2022)
- Developed recommendation systems and clustering models in Scikit-learn and PySpark (Apache Spark), boosting CTR by 19%.
- Worked on model documentation and helped with dashboard updates for sales teams.

Education
M.Tech in Artificial Intelligence & Data Science — IIIT Hyderabad (2021)

Skills
Python, SQL, Pandas, NumPy, Scikit-learn, PyTorch, TensorFlow, HuggingFace, LangChain, spaCy, NLTK, FastAPI, Docker, AWS, PostgreSQL, BigQuery, FAISS, Pinecone, Machine Learning, Deep Learning, NLP, Generative AI, LLMs, RAG, Prompt Engineering, Feature Engineering, Statistical Modeling, A/B Testing, Data Visualization, Tableau, Apache Spark, Airflow, MLOps, Git, Communication, Critical Thinking

Projects
- LegalClause Extractor: Fine-tuned RoBERTa transformer achieving 91.4% F1 score on 18,000 contract paragraphs.

Certifications
- DeepLearning.AI Natural Language Processing Specialization""",
    },
    {
        "candidate_name": "Kavya Nair",
        "email": "kavya.nair@example.edu",
        "target_role": "Cybersecurity Analyst (SOC & AppSec)",
        "experience_years": 3.0,
        "location": "Pune, India",
        "content": """Kavya Nair
kavya.nair@example.edu | +91 98230 77815 | linkedin.com/in/kavyanairsec | github.com/kavyasec | Pune

Professional Summary
Cybersecurity Analyst specializing in SOC Operations, Threat Hunting, Application Security, and Cloud Hardening across SaaS environments.

Experience
Security Analyst II — ShieldStack Cyber (2022 – Present)
- Triaged 150+ weekly security alerts in Splunk SIEM and ELK Stack, reducing mean time to respond (MTTR) by 46% through automated Python and Bash playbooks.
- Executed 32 web and API penetration testing and vulnerability assessment engagements using Burp Suite, Nmap, and OWASP Top 10 methodology, remediating 48 critical/high vulnerabilities.
- Conducted packet-level incident response with Wireshark, tuned Suricata IDS/IPS signatures, and hardened 90+ Linux servers and firewall rules.
- Embedded DevSecOps SAST/DAST scanning and IAM least-privilege Zero Trust policies into GitLab CI/CD pipelines, lowering pre-release flaws by 61%.
- Led technical writing for ISO 27001, SOC 2, and NIST CSF evidence collection, achieving zero audit non-conformities.

Junior SOC Analyst — NetGuard India (2021 – 2022)
- Monitored SSL/TLS certificate expiry, OAuth2 token anomalies, and endpoint telemetry across 2,800+ workstations.
- Assisted with phishing awareness sessions and handled routine ticket escalations.

Education
B.E. in Information Technology — College of Engineering Pune (2021)

Technical Skills
Cybersecurity, SIEM, Splunk, ELK Stack, Wireshark, Burp Suite, Nmap, Metasploit, OWASP, Penetration Testing, Vulnerability Assessment, Threat Hunting, Incident Response, SOC Operations, IDS/IPS, Firewall, Zero Trust, IAM, OAuth, SSL/TLS, Cryptography, DevSecOps, SAST, DAST, ISO 27001, SOC 2, NIST, GDPR, Linux, Python, Bash, Docker, AWS, Git, Technical Writing, Collaboration

Projects
- HomeLab SOC Range: Built a Splunk + Suricata threat detection lab simulating brute-force and lateral movement attacks.

Certifications
- CompTIA Security+ | Certified Ethical Hacker (CEH)""",
    },
    {
        "candidate_name": "Vikram Iyer",
        "email": "vikram.iyer@example.edu",
        "target_role": "Product Manager — B2B SaaS Platform",
        "experience_years": 5.0,
        "location": "Mumbai, India",
        "content": """Vikram Iyer
vikram.iyer@example.edu | +91 98201 33904 | linkedin.com/in/vikramiyerpm | portfolio.vikramiyer.in | Mumbai

Summary
Data-driven B2B SaaS Product Manager with 5 years scaling workflow automation platforms from ₹12 Cr to ₹48 Cr ARR through disciplined roadmapping, experimentation, and cross-functional leadership.

Experience
Senior Product Manager — WorkFlowHQ (2022 – Present)
- Owned product strategy, quarterly roadmapping, and OKR execution for 3 enterprise squads (18 engineers & designers), driving 38% net revenue expansion to ₹48 Cr ARR.
- Conducted 65+ structured user research interviews, competitive analysis, and Figma wireframing cycles that lifted onboarding activation from 41% to 69%.
- Launched a usage-based pricing strategy and Stripe billing tier across 1,900+ customers, increasing average contract value (ACV) by 27%.
- Executed 24 A/B testing experiments using SQL, Mixpanel, Amplitude, and Google Analytics, cutting churn by 19% in mid-market cohorts.
- Directed cross-functional go-to-market launches with Sales (Salesforce/HubSpot) and Customer Success, documenting PRDs in Confluence and tracking Jira sprints under Agile Scrum.

Product Analyst — CloudCart Technologies (2019 – 2022)
- Built Excel and Tableau KPI tracking dashboards measuring cohort retention, funnel drop-off, and feature adoption for 40+ executive stakeholder management reviews.
- Worked on release notes and helped coordinate QA timelines across mobile and web teams.

Education
MBA in Product & Strategy — S.P. Jain Institute of Management, Mumbai (2019)
B.Tech in Computer Science — NIT Surathkal (2017)

Skills
Product Strategy, Roadmapping, User Research, Wireframing, Figma, Stakeholder Management, Agile, Scrum, KPI Tracking, OKR, Go-to-Market, Competitive Analysis, Pricing Strategy, Cross-Functional Leadership, Communication, Customer Empathy, Presentation, SQL, Excel, Google Analytics, Mixpanel, Amplitude, A/B Testing, Hypothesis Testing, Jira, Confluence, Technical Writing, Tableau, Salesforce, HubSpot, Stripe, REST APIs

Certifications
- Reforge Product Strategy & Growth Series""",
    },
    {
        "candidate_name": "Siddharth Patel",
        "email": "siddharth.patel@example.edu",
        "target_role": "Backend / Junior Python Developer",
        "experience_years": 1.5,
        "location": "Ahmedabad, India",
        "content": """Siddharth Patel
siddharth.patel@example.edu | +91 97250 11208 | github.com/siddharthp | Ahmedabad

Objective
Aspiring Backend and Data Developer with 1.5 years of internship and junior engineering experience in Python, Django, Flask, SQL, and REST APIs.

Experience
Junior Python Developer — OrbitSoft Solutions (2023 – Present)
- Developed CRUD REST APIs using Flask, Django, and PostgreSQL for an internal inventory tracker used by 350+ staff.
- Wrote Pytest unit tests increasing module coverage by 22% and resolved 40+ Jira backlog defects.
- Worked on database backup scripts and helped the senior team migrate static assets to Docker containers.
- Responsible for maintaining Git repositories and basic Linux server logs.

Software Intern — ByteSpark Labs (2022 – 2023)
- Assisted with Pandas and NumPy data cleaning notebooks and simple Scikit-learn regression models for sales forecasting.
- Built a small frontend dashboard using HTML, CSS, JavaScript, and React basics.

Education
B.Tech in Computer Engineering — Nirma University, Ahmedabad (2023)

Skills
Python, JavaScript, SQL, HTML, CSS, Django, Flask, React, Pandas, NumPy, Scikit-learn, PostgreSQL, MySQL, SQLite, Docker, Linux, Git, GitHub, Jira, Pytest, REST APIs, Communication, Teamwork

Projects
- Campus Placement Portal: Built Flask + SQLite web app handling 600+ student registrations with automated email notifications.
- Movie Recommender: Created cosine similarity recommendation system in Python and Scikit-learn achieving 0.84 RMSE.""",
    },
    {
        "candidate_name": "Meera Krishnan",
        "email": "meera.krishnan@example.edu",
        "target_role": "Business & Data Analyst",
        "experience_years": 2.5,
        "location": "Chennai, India",
        "content": """Meera Krishnan
meera.krishnan@example.edu | +91 94440 88651 | linkedin.com/in/meerakrish | Chennai

Summary
Analytical Business & Data Analyst with 2.5 years translating SQL, Excel, Power BI, and Google Analytics insights into KPI growth and stakeholder decisions.

Experience
Data & Business Analyst — RetailPulse India (2022 – Present)
- Built 12 executive Power BI and Tableau dashboards tracking ₹32 Cr quarterly GMV, cutting manual weekly Excel reporting by 72%.
- Analyzed customer funnel drop-offs using SQL, Python, Pandas, and Google Analytics, driving a 14% improvement in checkout conversion.
- Conducted A/B testing, statistical modeling, and user research surveys for pricing strategy experiments across 6 regional markets.
- Led sprint metrics reviews in Jira and Confluence, presenting weekly KPI tracking readouts to product and finance stakeholders.

Junior Analyst — FinBridge Advisory (2021 – 2022)
- Helped with competitive analysis slide decks and supported senior managers in quarterly forecasting spreadsheets.
- Participated in agile standups and worked on data validation checklists for MySQL extracts.

Education
B.Sc in Data Science & Analytics — Loyola College, Chennai (2021)

Skills
SQL, Python, Excel, Power BI, Tableau, Data Visualization, Pandas, Statistical Modeling, Hypothesis Testing, A/B Testing, Google Analytics, Mixpanel, MySQL, PostgreSQL, KPI Tracking, Stakeholder Management, Competitive Analysis, Pricing Strategy, User Research, Jira, Confluence, Agile, Communication, Presentation, Critical Thinking

Certifications
- Microsoft Certified: Power BI Data Analyst Associate""",
    },
]


# ---------------------------------------------------------------------------
# Database Connection & Initialization
# ---------------------------------------------------------------------------

@contextmanager
def get_conn(db_path: Path | str = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str = DEFAULT_DB_PATH, *, seed: bool = True) -> None:
    """Create schema and seed realistic sample records if database is empty."""
    with get_conn(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                department TEXT NOT NULL DEFAULT '',
                experience_level TEXT NOT NULL DEFAULT '',
                salary_range TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL,
                skills_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_name TEXT NOT NULL,
                email TEXT NOT NULL DEFAULT '',
                target_role TEXT NOT NULL DEFAULT '',
                experience_years REAL NOT NULL DEFAULT 0.0,
                location TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL,
                skills_json TEXT NOT NULL DEFAULT '[]',
                word_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_id INTEGER,
                job_id INTEGER,
                candidate_name TEXT NOT NULL,
                job_title TEXT NOT NULL,
                composite_score REAL NOT NULL,
                skill_coverage REAL NOT NULL,
                tfidf_similarity REAL NOT NULL,
                ats_score REAL NOT NULL,
                star_score REAL NOT NULL,
                match_tier TEXT NOT NULL,
                matched_count INTEGER NOT NULL,
                missing_count INTEGER NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE SET NULL,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE SET NULL
            );
            """
        )

    if not seed:
        return

    with get_conn(db_path) as conn:
        job_count = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        resume_count = conn.execute("SELECT COUNT(*) FROM resumes").fetchone()[0]

    if job_count == 0:
        for job in SEED_JOBS:
            create_job(job, db_path=db_path)

    if resume_count == 0:
        for res in SEED_RESUMES:
            create_resume(res, db_path=db_path)

    # Seed initial real computed match analyses so Dashboard is lively on first launch
    with get_conn(db_path) as conn:
        analysis_count = conn.execute("SELECT COUNT(*) FROM analyses").fetchone()[0]

    if analysis_count == 0:
        jobs = list_jobs(db_path=db_path)
        resumes = list_resumes(db_path=db_path)
        if jobs and resumes:
            # Compute a rich curated set of cross-role + primary-role analyses
            all_res_texts = [r["content"] for r in resumes]
            pairs = [
                (0, 0),  # Ananya -> Full-Stack
                (1, 1),  # Rohan -> Data Scientist
                (2, 2),  # Kavya -> Cybersecurity
                (3, 3),  # Vikram -> Product Manager
                (4, 0),  # Siddharth -> Full-Stack
                (4, 1),  # Siddharth -> Data Scientist
                (5, 3),  # Meera -> Product Manager
                (5, 1),  # Meera -> Data Scientist
                (0, 1),  # Ananya -> Data Scientist
                (1, 0),  # Rohan -> Full-Stack
            ]
            for r_idx, j_idx in pairs:
                if r_idx < len(resumes) and j_idx < len(jobs):
                    res = resumes[r_idx]
                    job = jobs[j_idx]
                    bg = [t for k, t in enumerate(all_res_texts) if k != r_idx]
                    result = analyze_resume_against_jd(
                        res["content"],
                        f"{job['title']}\n{job['description']}",
                        job_title=job["title"],
                        candidate_name=res["candidate_name"],
                        background_corpus=bg,
                    )
                    save_analysis(
                        result,
                        resume_id=res["id"],
                        job_id=job["id"],
                        db_path=db_path,
                    )


# ---------------------------------------------------------------------------
# Row Deserialization Helpers
# ---------------------------------------------------------------------------

def _job_row(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["skills"] = json.loads(data.pop("skills_json", "[]") or "[]")
    return data


def _resume_row(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["skills"] = json.loads(data.pop("skills_json", "[]") or "[]")
    return data


def _analysis_row(row: sqlite3.Row, *, include_full: bool = False) -> dict[str, Any]:
    data = dict(row)
    full_json = data.pop("result_json", "{}")
    if include_full:
        data["result"] = json.loads(full_json or "{}")
    return data


# ---------------------------------------------------------------------------
# Jobs CRUD
# ---------------------------------------------------------------------------

def list_jobs(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY id ASC").fetchall()
        return [_job_row(r) for r in rows]


def get_job(job_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return _job_row(row) if row else None


def create_job(payload: dict[str, Any], db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    title = str(payload.get("title", "")).strip()
    description = str(payload.get("description", "")).strip()
    if not title or not description:
        raise ValueError("Job title and description are required.")
    skills = extract_skills(f"{title}\n{description}")["skills"]
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO jobs (title, company, location, department, experience_level, salary_range, description, skills_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                str(payload.get("company", "")).strip(),
                str(payload.get("location", "")).strip(),
                str(payload.get("department", "")).strip(),
                str(payload.get("experience_level", "")).strip(),
                str(payload.get("salary_range", "")).strip(),
                description,
                json.dumps(skills),
                _utc_now(),
            ),
        )
        new_id = cur.lastrowid
    return get_job(int(new_id), db_path=db_path)  # type: ignore[return-value]


def update_job(job_id: int, payload: dict[str, Any], db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    existing = get_job(job_id, db_path=db_path)
    if not existing:
        return None
    title = str(payload.get("title", existing["title"])).strip()
    description = str(payload.get("description", existing["description"])).strip()
    if not title or not description:
        raise ValueError("Job title and description are required.")
    skills = extract_skills(f"{title}\n{description}")["skills"]
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE jobs
            SET title=?, company=?, location=?, department=?, experience_level=?, salary_range=?, description=?, skills_json=?
            WHERE id=?
            """,
            (
                title,
                str(payload.get("company", existing["company"])).strip(),
                str(payload.get("location", existing["location"])).strip(),
                str(payload.get("department", existing["department"])).strip(),
                str(payload.get("experience_level", existing["experience_level"])).strip(),
                str(payload.get("salary_range", existing["salary_range"])).strip(),
                description,
                json.dumps(skills),
                job_id,
            ),
        )
    return get_job(job_id, db_path=db_path)


def delete_job(job_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> bool:
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Resumes CRUD
# ---------------------------------------------------------------------------

def list_resumes(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM resumes ORDER BY id ASC").fetchall()
        return [_resume_row(r) for r in rows]


def get_resume(resume_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,)).fetchone()
        return _resume_row(row) if row else None


def create_resume(payload: dict[str, Any], db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    candidate_name = str(payload.get("candidate_name", "")).strip()
    content = str(payload.get("content", "")).strip()
    if not candidate_name or not content:
        raise ValueError("Candidate name and resume content are required.")
    try:
        exp_years = float(payload.get("experience_years", 0) or 0)
    except (TypeError, ValueError):
        exp_years = 0.0
    skills = extract_skills(content)["skills"]
    word_count = len(content.split())
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO resumes (candidate_name, email, target_role, experience_years, location, content, skills_json, word_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                candidate_name,
                str(payload.get("email", "")).strip(),
                str(payload.get("target_role", "")).strip(),
                max(0.0, exp_years),
                str(payload.get("location", "")).strip(),
                content,
                json.dumps(skills),
                word_count,
                _utc_now(),
            ),
        )
        new_id = cur.lastrowid
    return get_resume(int(new_id), db_path=db_path)  # type: ignore[return-value]


def update_resume(resume_id: int, payload: dict[str, Any], db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    existing = get_resume(resume_id, db_path=db_path)
    if not existing:
        return None
    candidate_name = str(payload.get("candidate_name", existing["candidate_name"])).strip()
    content = str(payload.get("content", existing["content"])).strip()
    if not candidate_name or not content:
        raise ValueError("Candidate name and resume content are required.")
    try:
        exp_years = float(payload.get("experience_years", existing["experience_years"]) or 0)
    except (TypeError, ValueError):
        exp_years = float(existing["experience_years"])
    skills = extract_skills(content)["skills"]
    word_count = len(content.split())
    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE resumes
            SET candidate_name=?, email=?, target_role=?, experience_years=?, location=?, content=?, skills_json=?, word_count=?
            WHERE id=?
            """,
            (
                candidate_name,
                str(payload.get("email", existing["email"])).strip(),
                str(payload.get("target_role", existing["target_role"])).strip(),
                max(0.0, exp_years),
                str(payload.get("location", existing["location"])).strip(),
                content,
                json.dumps(skills),
                word_count,
                resume_id,
            ),
        )
    return get_resume(resume_id, db_path=db_path)


def delete_resume(resume_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> bool:
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM resumes WHERE id = ?", (resume_id,))
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Analyses History & Dashboard Aggregations
# ---------------------------------------------------------------------------

def save_analysis(
    result: dict[str, Any],
    *,
    resume_id: int | None = None,
    job_id: int | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO analyses (
                resume_id, job_id, candidate_name, job_title,
                composite_score, skill_coverage, tfidf_similarity,
                ats_score, star_score, match_tier, matched_count, missing_count,
                result_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                resume_id,
                job_id,
                result.get("candidate_name") or "Custom Candidate",
                result.get("job_title") or "Custom Job Description",
                float(result["composite_score"]),
                float(result["breakdown"]["skill_coverage"]),
                float(result["breakdown"]["tfidf_similarity"]),
                float(result["breakdown"]["ats_readiness"]),
                float(result["breakdown"]["star_impact"]),
                result["match_tier"],
                int(result["skills"]["matched_count"]),
                int(result["skills"]["missing_count"]),
                json.dumps(result),
                _utc_now(),
            ),
        )
        new_id = cur.lastrowid
    return get_analysis(int(new_id), db_path=db_path)  # type: ignore[return-value]


def list_analyses(
    *,
    limit: int = 100,
    job_id: int | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        if job_id is not None:
            rows = conn.execute(
                "SELECT * FROM analyses WHERE job_id = ? ORDER BY id DESC LIMIT ?",
                (job_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM analyses ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_analysis_row(r, include_full=False) for r in rows]


def get_analysis(analysis_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
        return _analysis_row(row, include_full=True) if row else None


def delete_analysis(analysis_id: int, db_path: Path | str = DEFAULT_DB_PATH) -> bool:
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
        return cur.rowcount > 0


def get_dashboard_stats(db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    """Compute real overview metrics, score distribution buckets, and top skill gaps."""
    jobs = list_jobs(db_path=db_path)
    resumes = list_resumes(db_path=db_path)
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM analyses ORDER BY id DESC").fetchall()

    scores = [float(r["composite_score"]) for r in rows]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    avg_ats = round(sum(float(r["ats_score"]) for r in rows) / len(rows), 1) if rows else 0.0
    strong_matches = sum(1 for r in rows if r["composite_score"] >= 76)

    # Distribution histogram buckets
    buckets = [
        {"label": "0–39%", "min": 0, "max": 40, "count": 0, "color": "#DC2626"},
        {"label": "40–54%", "min": 40, "max": 55, "count": 0, "color": "#D97706"},
        {"label": "55–69%", "min": 55, "max": 70, "count": 0, "color": "#2563EB"},
        {"label": "70–84%", "min": 70, "max": 85, "count": 0, "color": "#059669"},
        {"label": "85–100%", "min": 85, "max": 101, "count": 0, "color": "#047857"},
    ]
    for s in scores:
        for b in buckets:
            if b["min"] <= s < b["max"]:
                b["count"] += 1
                break

    # Aggregate top missing skills across saved analyses
    gap_counts: dict[str, int] = {}
    tier_counts: dict[str, int] = {
        "Strong Match": 0,
        "Good Match": 0,
        "Moderate Match": 0,
        "Needs Work": 0,
    }
    for r in rows:
        tier_counts[r["match_tier"]] = tier_counts.get(r["match_tier"], 0) + 1
        try:
            payload = json.loads(r["result_json"] or "{}")
            for sk in payload.get("skills", {}).get("missing_skills", []):
                name = sk["name"]
                gap_counts[name] = gap_counts.get(name, 0) + 1
        except (ValueError, KeyError, TypeError):
            continue

    top_gaps = [
        {"skill": name, "count": count}
        for name, count in sorted(gap_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    ]

    # Per-job average composite score
    job_avgs: dict[int, list[float]] = {}
    for r in rows:
        if r["job_id"] is not None:
            job_avgs.setdefault(int(r["job_id"]), []).append(float(r["composite_score"]))
    job_overview = [
        {
            "id": j["id"],
            "title": j["title"],
            "company": j["company"],
            "skill_count": len(j["skills"]),
            "analyses_count": len(job_avgs.get(j["id"], [])),
            "avg_score": round(sum(job_avgs[j["id"]]) / len(job_avgs[j["id"]]), 1)
            if job_avgs.get(j["id"])
            else 0.0,
        }
        for j in jobs
    ]

    recent = [_analysis_row(r, include_full=False) for r in rows[:8]]

    return {
        "kpis": {
            "total_jobs": len(jobs),
            "total_resumes": len(resumes),
            "total_analyses": len(rows),
            "avg_match_score": avg_score,
            "avg_ats_score": avg_ats,
            "strong_matches": strong_matches,
        },
        "score_distribution": buckets,
        "tier_distribution": tier_counts,
        "top_skill_gaps": top_gaps,
        "job_overview": job_overview,
        "recent_analyses": recent,
    }
