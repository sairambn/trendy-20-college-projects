"""Core NLP, TF-IDF, Skill-Gap, ATS Readiness & STAR Bullet Scoring Engine.

100% pure Python 3 standard library — zero external dependencies.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Any

# ---------------------------------------------------------------------------
# 1. Stopwords (English + Resume/JD Boilerplate)
# ---------------------------------------------------------------------------

STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "for",
        "from", "has", "have", "had", "having", "he", "her", "hers", "him", "his",
        "how", "i", "if", "in", "into", "is", "it", "its", "just", "me", "more",
        "most", "my", "no", "nor", "not", "of", "on", "once", "only", "or", "other",
        "our", "ours", "out", "over", "own", "same", "she", "should", "so", "some",
        "such", "than", "that", "the", "their", "theirs", "them", "then", "there",
        "these", "they", "this", "those", "through", "to", "too", "under", "until",
        "up", "very", "was", "we", "were", "what", "when", "where", "which", "while",
        "who", "whom", "why", "will", "with", "would", "you", "your", "yours",
        "about", "above", "across", "after", "again", "against", "all", "also",
        "am", "among", "any", "because", "before", "below", "between", "both",
        "but", "can", "cannot", "could", "did", "do", "does", "doing", "done",
        "down", "during", "each", "either", "etc", "even", "every", "few", "further",
        "get", "got", "here", "including", "like", "may", "might", "much", "must",
        "need", "needs", "new", "next", "now", "off", "one", "per", "please",
        "shall", "since", "still", "take", "well", "within", "without", "work",
        "ability", "across", "along", "around", "based", "candidate", "company",
        "currently", "date", "day", "dear", "description", "education", "equal",
        "experience", "experienced", "familiarity", "field", "following", "good",
        "great", "help", "high", "highly", "ideal", "impact", "job", "join",
        "knowledge", "level", "looking", "make", "member", "minimum", "multiple",
        "necessary", "opportunity", "organization", "part", "people", "plus",
        "position", "preferred", "professional", "proficient", "proven", "provide",
        "related", "relevant", "required", "requirements", "responsibilities",
        "role", "seeking", "skills", "skill", "strong", "summary", "team", "teams",
        "time", "title", "type", "understanding", "use", "used", "using", "various",
        "want", "working", "year", "years", "yrs", "yr", "eg", "ie", "via",
    }
)

# ---------------------------------------------------------------------------
# 2. Curated Skill Taxonomy (155+ Skills across 8 Categories)
# ---------------------------------------------------------------------------

SKILL_TAXONOMY: dict[str, list[str]] = {
    "Languages": [
        "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
        "sql", "r", "scala", "kotlin", "swift", "php", "ruby", "bash", "powershell",
        "html", "css", "matlab", "solidity", "dart",
    ],
    "Frameworks & Libraries": [
        "react", "next.js", "vue.js", "angular", "svelte", "node.js", "express.js",
        "django", "flask", "fastapi", "spring boot", ".net", "graphql", "rest apis",
        "tailwind css", "redux", "pandas", "numpy", "scikit-learn", "pytorch",
        "tensorflow", "keras", "huggingface", "langchain", "spacy", "nltk",
        "opencv", "pytest", "jest", "playwright", "selenium", "flutter", "react native",
    ],
    "Cloud & DevOps": [
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible",
        "jenkins", "github actions", "gitlab ci", "ci/cd", "linux", "nginx",
        "apache", "helm", "prometheus", "grafana", "datadog", "elk stack",
        "serverless", "microservices", "load balancing", "cloudformation",
        "vercel", "cloudflare",
    ],
    "Data & AI/ML": [
        "machine learning", "deep learning", "natural language processing",
        "computer vision", "large language models", "generative ai", "rag",
        "prompt engineering", "feature engineering", "time series",
        "statistical modeling", "hypothesis testing", "a/b testing",
        "data visualization", "power bi", "tableau", "etl", "apache spark",
        "apache kafka", "airflow", "dbt", "snowflake", "bigquery",
        "databricks", "mlops", "model deployment", "embeddings", "vector databases",
        "sentiment analysis", "text classification", "topic modeling",
        "recommendation systems", "regression", "clustering",
    ],
    "Databases & Storage": [
        "postgresql", "mysql", "mongodb", "redis", "sqlite", "oracle",
        "sql server", "elasticsearch", "cassandra", "dynamodb", "neo4j",
        "firebase", "supabase", "pinecone", "faiss", "s3", "data warehousing",
        "database indexing",
    ],
    "Security & Compliance": [
        "cybersecurity", "siem", "splunk", "wireshark", "burp suite", "nmap",
        "metasploit", "owasp", "penetration testing", "vulnerability assessment",
        "threat hunting", "incident response", "soc operations", "ids/ips",
        "firewall", "zero trust", "iam", "oauth", "jwt", "ssl/tls",
        "cryptography", "devsecops", "sast", "dast", "iso 27001", "gdpr",
        "soc 2", "nist", "malware analysis", "digital forensics",
    ],
    "Tools & Platforms": [
        "git", "github", "gitlab", "jira", "confluence", "figma", "notion",
        "postman", "swagger", "excel", "google analytics", "mixpanel",
        "amplitude", "hubspot", "salesforce", "stripe", "sentry", "slack",
        "vs code", "jupyter", "docker compose", "swagger/openapi",
    ],
    "Soft Skills & Product": [
        "product strategy", "roadmapping", "user research", "wireframing",
        "stakeholder management", "agile", "scrum", "kanban", "kpi tracking",
        "okr", "go-to-market", "competitive analysis", "pricing strategy",
        "cross-functional leadership", "communication", "problem solving",
        "critical thinking", "mentoring", "technical writing", "presentation",
        "project management", "time management", "collaboration",
        "decision making", "customer empathy",
    ],
}

# Remove exact duplicates while keeping category mapping
ALL_SKILLS: dict[str, str] = {}
for _cat, _skills in SKILL_TAXONOMY.items():
    for _sk in _skills:
        ALL_SKILLS[_sk] = _cat

# Reverse synonym normalization map -> canonical skill name
SKILL_SYNONYMS: dict[str, str] = {
    # Languages
    "js": "javascript",
    "ecmascript": "javascript",
    "es6": "javascript",
    "ts": "typescript",
    "py": "python",
    "python3": "python",
    "cpp": "c++",
    "csharp": "c#",
    "golang": "go",
    "shell scripting": "bash",
    "sh": "bash",
    "html5": "html",
    "css3": "css",
    # Frameworks
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "vuejs": "vue.js",
    "vue": "vue.js",
    "angularjs": "angular",
    "nodejs": "node.js",
    "node": "node.js",
    "express": "express.js",
    "expressjs": "express.js",
    "springboot": "spring boot",
    "dotnet": ".net",
    "asp.net": ".net",
    "rest api": "rest apis",
    "restful": "rest apis",
    "restful api": "rest apis",
    "restful apis": "rest apis",
    "tailwind": "tailwind css",
    "tailwindcss": "tailwind css",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "torch": "pytorch",
    "hugging face": "huggingface",
    "transformers": "huggingface",
    "hf": "huggingface",
    "openapi": "swagger/openapi",
    # Cloud & DevOps
    "amazon web services": "aws",
    "ec2": "aws",
    "microsoft azure": "azure",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "k8s": "kubernetes",
    "kube": "kubernetes",
    "cicd": "ci/cd",
    "ci-cd": "ci/cd",
    "continuous integration": "ci/cd",
    "continuous deployment": "ci/cd",
    "continuous delivery": "ci/cd",
    "gh actions": "github actions",
    "gitlab ci/cd": "gitlab ci",
    "elk": "elk stack",
    "kibana": "elk stack",
    "logstash": "elk stack",
    "aws lambda": "serverless",
    "ubuntu": "linux",
    "debian": "linux",
    "centos": "linux",
    "unix": "linux",
    "docker-compose": "docker compose",
    # Data & AI
    "ml": "machine learning",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "text mining": "natural language processing",
    "cv": "computer vision",
    "llm": "large language models",
    "llms": "large language models",
    "gen ai": "generative ai",
    "genai": "generative ai",
    "retrieval augmented generation": "rag",
    "retrieval-augmented generation": "rag",
    "ab testing": "a/b testing",
    "split testing": "a/b testing",
    "powerbi": "power bi",
    "spark": "apache spark",
    "pyspark": "apache spark",
    "kafka": "apache kafka",
    "apache airflow": "airflow",
    "vector db": "vector databases",
    "vector database": "vector databases",
    "chromadb": "vector databases",
    "qdrant": "vector databases",
    "weaviate": "vector databases",
    "recsys": "recommendation systems",
    "recommender systems": "recommendation systems",
    "data viz": "data visualization",
    "matplotlib": "data visualization",
    "seaborn": "data visualization",
    "plotly": "data visualization",
    "forecasting": "time series",
    "arima": "time series",
    "statistics": "statistical modeling",
    "stat modeling": "statistical modeling",
    # Databases
    "postgres": "postgresql",
    "psql": "postgresql",
    "mongo": "mongodb",
    "mssql": "sql server",
    "ms sql": "sql server",
    "elastic": "elasticsearch",
    "dynamo": "dynamodb",
    "aws s3": "s3",
    "amazon s3": "s3",
    "data warehouse": "data warehousing",
    "indexing": "database indexing",
    "rdbms": "sql",
    # Security
    "infosec": "cybersecurity",
    "appsec": "cybersecurity",
    "information security": "cybersecurity",
    "pentesting": "penetration testing",
    "pen testing": "penetration testing",
    "pentest": "penetration testing",
    "burpsuite": "burp suite",
    "vuln assessment": "vulnerability assessment",
    "vapt": "vulnerability assessment",
    "soc": "soc operations",
    "ids": "ids/ips",
    "ips": "ids/ips",
    "snort": "ids/ips",
    "suricata": "ids/ips",
    "firewalls": "firewall",
    "identity and access management": "iam",
    "oauth2": "oauth",
    "oauth 2.0": "oauth",
    "tls": "ssl/tls",
    "ssl": "ssl/tls",
    "https": "ssl/tls",
    "owasp top 10": "owasp",
    "iso27001": "iso 27001",
    "soc2": "soc 2",
    "nist csf": "nist",
    "forensics": "digital forensics",
    "edr": "siem",
    "crowdstrike": "siem",
    "qradar": "siem",
    "sentinel": "siem",
    # Tools
    "ms excel": "excel",
    "microsoft excel": "excel",
    "spreadsheets": "excel",
    "ga4": "google analytics",
    "jupyter notebook": "jupyter",
    "vscode": "vs code",
    "visual studio code": "vs code",
    "version control": "git",
    "prd": "technical writing",
    "prds": "technical writing",
    "documentation": "technical writing",
    # Soft Skills & Product
    "roadmap": "roadmapping",
    "product roadmap": "roadmapping",
    "product roadmapping": "roadmapping",
    "ux research": "user research",
    "user interviews": "user research",
    "wireframe": "wireframing",
    "prototyping": "wireframing",
    "stakeholders": "stakeholder management",
    "kpi": "kpi tracking",
    "kpis": "kpi tracking",
    "metrics tracking": "kpi tracking",
    "okrs": "okr",
    "gtm": "go-to-market",
    "go to market": "go-to-market",
    "competitor analysis": "competitive analysis",
    "market research": "competitive analysis",
    "pricing": "pricing strategy",
    "cross functional": "cross-functional leadership",
    "cross-functional": "cross-functional leadership",
    "teamwork": "collaboration",
    "public speaking": "presentation",
    "presentations": "presentation",
    "mentorship": "mentoring",
    "coaching": "mentoring",
}

# Build regex lookup table sorted longest-first for accurate matching
def _compile_skill_pattern(term: str) -> re.Pattern[str]:
    escaped = re.escape(term)
    # Use custom boundary so terms containing +, #, . (c++, c#, .net, node.js) match accurately
    return re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", re.IGNORECASE)


_SKILL_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = []
_seen_pairs: set[tuple[str, str]] = set()
for _term, _canon in sorted(
    {**{s: s for s in ALL_SKILLS}, **SKILL_SYNONYMS}.items(),
    key=lambda kv: len(kv[0]),
    reverse=True,
):
    if _canon not in ALL_SKILLS:
        continue
    # Avoid matching bare single letter "r" falsely in normal words/initials unless explicitly listed
    if _term == "r":
        pat = re.compile(
            r"(?:(?<=[\s,;/(\[])R(?=[\s,;/)\]])|R\s+programming|language\s+R|R\s+language)",
            re.UNICODE,
        )
    elif _term == "go":
        pat = re.compile(
            r"(?:(?<=[\s,;/(\[])(?:Go|Golang)(?=[\s,;/)\]])|Go\s+(?:programming|language|backend|services|microservices))",
            re.UNICODE,
        )
    else:
        pat = _compile_skill_pattern(_term)
    pair = (_term, _canon)
    if pair not in _seen_pairs:
        _seen_pairs.add(pair)
        _SKILL_PATTERNS.append((_term, _canon, pat))

# Category weights for Skill Coverage scoring (technical skills weighted slightly higher)
CATEGORY_WEIGHTS: dict[str, float] = {
    "Languages": 1.25,
    "Frameworks & Libraries": 1.20,
    "Cloud & DevOps": 1.15,
    "Data & AI/ML": 1.25,
    "Databases & Storage": 1.10,
    "Security & Compliance": 1.20,
    "Tools & Platforms": 0.90,
    "Soft Skills & Product": 0.95,
}

# Learning time & concrete project hints for Upskilling Roadmap
CATEGORY_DEFAULTS: dict[str, tuple[str, int, str]] = {
    "Languages": ("Intermediate", 24, "Build and unit-test a CLI tool plus a REST mini-service using idiomatic patterns."),
    "Frameworks & Libraries": ("Intermediate", 20, "Create a CRUD web app or ML pipeline module and deploy it with clean tests."),
    "Cloud & DevOps": ("Intermediate", 18, "Containerize an existing project and automate build-test-deploy in a cloud sandbox."),
    "Data & AI/ML": ("Advanced", 28, "Train, evaluate, and benchmark a reproducible notebook + API endpoint on a public dataset."),
    "Databases & Storage": ("Intermediate", 16, "Design a normalized schema, benchmark indexed queries, and write migration scripts."),
    "Security & Compliance": ("Intermediate", 22, "Run a lab audit in a legal sandbox (DVWA/Juice Shop) and produce a remediation report."),
    "Tools & Platforms": ("Beginner", 8, "Adopt the tool in an active portfolio repo and document your workflow with screenshots."),
    "Soft Skills & Product": ("Beginner", 10, "Draft a structured case study (PRD, metrics tree, or retro) from a real project."),
}

SPECIFIC_SKILL_GUIDES: dict[str, tuple[str, int, str]] = {
    "kubernetes": ("Intermediate", 24, "Deploy a 3-tier app to Minikube/kind using Deployments, Services, ConfigMaps, and HPA."),
    "terraform": ("Intermediate", 18, "Write reusable IaC modules provisioning a VPC, compute instance, and managed DB with remote state."),
    "docker": ("Beginner", 12, "Write multi-stage Dockerfiles and a docker-compose stack with health checks and non-root users."),
    "aws": ("Intermediate", 30, "Build a serverless API using Lambda, API Gateway, DynamoDB/S3, and least-privilege IAM roles."),
    "ci/cd": ("Beginner", 10, "Set up GitHub Actions to run linting, unit tests, coverage, and container builds on every PR."),
    "postgresql": ("Intermediate", 16, "Optimize slow queries using EXPLAIN ANALYZE, composite/GIN indexes, and CTEs."),
    "redis": ("Beginner", 10, "Add cache-aside caching, rate limiting, and session storage to an API with TTL metrics."),
    "graphql": ("Intermediate", 16, "Implement a typed GraphQL schema with resolvers, DataLoader batching, and error handling."),
    "react": ("Intermediate", 26, "Ship an accessible dashboard with custom hooks, state management, and memoized charts."),
    "next.js": ("Intermediate", 22, "Build an SSR/ISR web app using App Router, server actions, and route handlers."),
    "typescript": ("Beginner", 14, "Migrate a JavaScript module to strict TypeScript with discriminated unions and generics."),
    "fastapi": ("Beginner", 12, "Build a typed async API with Pydantic validation, dependency injection, and OpenAPI docs."),
    "pytorch": ("Advanced", 32, "Fine-tune a transformer classifier with mixed precision, evaluation curves, and TorchScript export."),
    "large language models": ("Intermediate", 20, "Compare prompting, structured output, and evaluation harnesses across open-weight models."),
    "rag": ("Intermediate", 22, "Build a chunked retrieval pipeline with hybrid search, reranking, and citation scoring."),
    "mlops": ("Advanced", 28, "Track experiments, version datasets, automate model validation, and monitor drift."),
    "apache spark": ("Intermediate", 24, "Process a multi-GB CSV/Parquet dataset with PySpark DataFrames, joins, and partitioning."),
    "apache kafka": ("Intermediate", 20, "Build a producer/consumer event pipeline with consumer groups and dead-letter handling."),
    "siem": ("Intermediate", 22, "Ingest sample auth/network logs, write detection correlation rules, and triage alert dashboards."),
    "splunk": ("Intermediate", 20, "Author SPL queries, dashboards, and brute-force/exfiltration alerts on Boss of the SOC data."),
    "owasp": ("Beginner", 14, "Audit a sample web app against OWASP Top 10 (SQLi, XSS, SSRF, auth) and submit fixes."),
    "penetration testing": ("Advanced", 30, "Complete 5 guided web/network boxes and write an executive-ready vulnerability report."),
    "product strategy": ("Intermediate", 16, "Create a 1-page strategy memo covering ICP, positioning, moat, and North Star metric."),
    "a/b testing": ("Intermediate", 14, "Design an experiment doc with sample size power calculation, guardrails, and readout deck."),
    "sql": ("Beginner", 14, "Master window functions, CTEs, cohort retention queries, and funnel aggregations."),
    "tableau": ("Beginner", 12, "Publish an interactive KPI dashboard with calculated fields, filters, and drill-downs."),
    "power bi": ("Beginner", 12, "Model a star schema and build DAX measures for YoY growth and churn tracking."),
    "go": ("Intermediate", 20, "Write a concurrent HTTP worker service using goroutines, channels, and context timeouts."),
    "rust": ("Advanced", 36, "Build a memory-safe CLI parser with ownership idioms, Result handling, and benchmarks."),
}

# ---------------------------------------------------------------------------
# 3. ATS & STAR Bullet Action Verbs + Weak Phrases
# ---------------------------------------------------------------------------

STRONG_ACTION_VERBS: frozenset[str] = frozenset(
    {
        "accelerated", "achieved", "architected", "automated", "built", "championed",
        "consolidated", "created", "cut", "decreased", "delivered", "deployed",
        "designed", "developed", "diagnosed", "directed", "drove", "eliminated",
        "engineered", "enhanced", "established", "exceeded", "executed", "expanded",
        "facilitated", "formulated", "generated", "grew", "hardened", "identified",
        "implemented", "improved", "increased", "initiated", "integrated", "introduced",
        "investigated", "launched", "led", "lowered", "maximized", "mentored",
        "migrated", "minimized", "mitigated", "modernized", "negotiated", "optimized",
        "orchestrated", "owned", "partnered", "pioneered", "planned", "prioritized",
        "produced", "published", "raised", "re-architected", "rebuilt", "reduced",
        "refactored", "remediated", "resolved", "revamped", "scaled", "secured",
        "shipped", "simplified", "solved", "spearheaded", "standardized", "streamlined",
        "strengthened", "supervised", "surpassed", "transformed", "triaged", "tripled",
        "unified", "upgraded", "validated",
        # Present-tense forms too
        "architect", "automate", "build", "deliver", "deploy", "design", "develop",
        "engineer", "implement", "improve", "increase", "launch", "lead", "optimize",
        "orchestrate", "reduce", "refactor", "scale", "secure", "streamline",
    }
)

WEAK_PHRASES: tuple[str, ...] = (
    "worked on", "helped with", "helped to", "helped", "assisted with",
    "assisted in", "assisted", "responsible for", "tasked with", "involved in",
    "participated in", "handled", "dealt with", "did", "made", "tried to",
    "supported the", "contributed to", "various tasks", "duties included",
    "exposure to", "familiar with", "learned about", "attended", "was part of",
)

SECTION_KEYWORDS: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "objective", "profile", "about me", "professional summary"),
    "experience": ("experience", "employment", "work history", "career history", "internships", "internship"),
    "education": ("education", "academic", "b.tech", "b.e.", "m.tech", "mca", "b.sc", "m.sc", "bachelor", "master", "mba", "university", "college"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tech stack", "tools"),
    "projects": ("projects", "key projects", "academic projects", "portfolio", "selected work"),
    "certifications": ("certifications", "certification", "licenses", "awards", "achievements", "publications"),
}

METRIC_REGEX = re.compile(
    r"(?:"
    r"[\$₹€£]\s*\d[\d,\.]*\s*[kKmMbB]?\+?"
    r"|\b\d[\d,\.]*\s*%"
    r"|\b\d+(?:\.\d+)?\s*[xX]\b"
    r"|\b\d[\d,\.]*\s*\+\s*(?:users|customers|requests|endpoints|services|engineers|students|clients|downloads|models|pipelines|tickets|incidents|alerts|apis|microservices|teams|projects|countries|million|thousand|k|m)?\b"
    r"|\b\d+(?:\.\d+)?\s*(?:ms|sec|secs|seconds|mins|minutes|hrs|hours|days|weeks|months|tb|gb|mb|qps|rps|tps)\b"
    r"|\b\d{1,3}(?:,\d{3})+(?:\+)?\b"
    r"|\b(?:zero|doubled|tripled|halved|quadrupled)\b"
    r")",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# 4. NLP Preprocessing Pipeline
# ---------------------------------------------------------------------------

def _stem_token(word: str) -> str:
    """Lightweight, deterministic suffix stemmer (Porter-inspired)."""
    if len(word) <= 3:
        return word
    # Preserve tech tokens ending in digits or symbols
    if not word.isalpha():
        return word

    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("sses"):
        word = word[:-2]
    elif word.endswith("ations") and len(word) > 7:
        word = word[:-5] + "e"
    elif word.endswith("ation") and len(word) > 6:
        word = word[:-4] + "e"
    elif word.endswith("ition") and len(word) > 6:
        word = word[:-4] + "e"
    elif word.endswith("ment") and len(word) > 6:
        word = word[:-4]
    elif word.endswith("ness") and len(word) > 6:
        word = word[:-4]
    elif word.endswith("ities") and len(word) > 6:
        word = word[:-5] + "y"
    elif word.endswith("ity") and len(word) > 5:
        word = word[:-3]
    elif word.endswith("able") and len(word) > 6:
        word = word[:-4]
    elif word.endswith("ible") and len(word) > 6:
        word = word[:-4]
    elif word.endswith("ingly") and len(word) > 6:
        word = word[:-5]
    elif word.endswith("edly") and len(word) > 5:
        word = word[:-4]
    elif word.endswith("ing") and len(word) > 5:
        word = word[:-3]
        if len(word) >= 2 and word[-1] == word[-2] and word[-1] not in "lsz":
            word = word[:-1]
    elif word.endswith("ed") and len(word) > 4:
        word = word[:-2]
        if len(word) >= 2 and word[-1] == word[-2] and word[-1] not in "lsz":
            word = word[:-1]
    elif word.endswith("ers") and len(word) > 5:
        word = word[:-3]
    elif word.endswith("er") and len(word) > 4:
        word = word[:-2]
    elif word.endswith("ly") and len(word) > 4:
        word = word[:-2]
    elif word.endswith("es") and len(word) > 4:
        if word[-3] in "sxz" or word.endswith(("ches", "shes")):
            word = word[:-2]
        else:
            word = word[:-1]
    elif word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        word = word[:-1]
    return word


def normalize_text(text: str) -> str:
    """Lowercase and standardize whitespace & punctuation."""
    text = (text or "").lower()
    # Normalize unicode dashes/bullets/quotes
    text = re.sub(r"[–—―]", "-", text)
    text = re.sub(r"[“”„]", '"', text)
    text = re.sub(r"[‘’‚]", "'", text)
    text = re.sub(r"[•●▪▸►‣◦]", "\n- ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(
    text: str,
    *,
    remove_stopwords: bool = True,
    stem: bool = True,
    include_bigrams: bool = True,
) -> list[str]:
    """Run full NLP preprocessing pipeline and return unigram + bigram tokens."""
    cleaned = normalize_text(text)
    # Remove URLs and emails so they don't pollute semantic similarity
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", cleaned)
    cleaned = re.sub(r"[\w\.\+\-]+@[\w\-]+\.[\w\.\-]+", " ", cleaned)
    # Keep alphanumerics plus +, #, ., / inside technical terms like c++, c#, .net, ci/cd, node.js
    cleaned = re.sub(r"[^a-z0-9\+\#\./\-\s]", " ", cleaned)
    raw_tokens = re.findall(r"c\+\+|c#|\.net|[a-z0-9]+(?:[\+\#\./\-][a-z0-9]+)*", cleaned)

    unigrams: list[str] = []
    for tok in raw_tokens:
        if tok != ".net":
            tok = tok.strip(".-/")
        if not tok:
            continue
        # Drop pure numeric noise unless useful (like 27001, 2)
        if tok.isdigit() and len(tok) < 4:
            continue
        if len(tok) == 1 and tok not in {"r", "c"}:
            continue
        if remove_stopwords and tok in STOPWORDS:
            continue
        processed = _stem_token(tok) if stem else tok
        if remove_stopwords and processed in STOPWORDS:
            continue
        if processed:
            unigrams.append(processed)

    if not include_bigrams:
        return unigrams

    bigrams = [f"{unigrams[i]}_{unigrams[i + 1]}" for i in range(len(unigrams) - 1)]
    return unigrams + bigrams


def preprocess_summary(text: str) -> dict[str, Any]:
    """Return pipeline diagnostics for UI transparency & viva demonstration."""
    raw_words = re.findall(r"\b\w+\b", text or "")
    unigrams = tokenize(text, remove_stopwords=True, stem=True, include_bigrams=False)
    all_tokens = tokenize(text, remove_stopwords=True, stem=True, include_bigrams=True)
    return {
        "raw_word_count": len(raw_words),
        "filtered_unigram_count": len(unigrams),
        "bigram_count": max(0, len(all_tokens) - len(unigrams)),
        "unique_feature_count": len(set(all_tokens)),
        "sample_tokens": unigrams[:12],
    }


# ---------------------------------------------------------------------------
# 5. Real TF-IDF Vectorizer & Cosine Similarity Engine
# ---------------------------------------------------------------------------

def build_idf(corpus_tokens: list[list[str]]) -> dict[str, float]:
    """Compute smoothed Inverse Document Frequency across corpus.

    idf(t) = ln((1 + N) / (1 + df(t))) + 1
    """
    n_docs = len(corpus_tokens)
    if n_docs == 0:
        return {}
    df: Counter[str] = Counter()
    for tokens in corpus_tokens:
        for term in set(tokens):
            df[term] += 1
    return {term: math.log((1.0 + n_docs) / (1.0 + count)) + 1.0 for term, count in df.items()}


def compute_tfidf_vector(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    """Compute sublinear L2-normalized TF-IDF vector for a tokenized document.

    tf_sublinear(t, d) = 1 + ln(count(t, d))  for count > 0
    w(t, d) = tf_sublinear(t, d) * idf(t)
    v(d) = w / ||w||_2
    """
    if not tokens:
        return {}
    counts = Counter(tokens)
    raw_weights: dict[str, float] = {}
    for term, count in counts.items():
        if term not in idf:
            continue
        tf = 1.0 + math.log(count)
        raw_weights[term] = tf * idf[term]

    norm = math.sqrt(sum(val * val for val in raw_weights.values()))
    if norm == 0.0:
        return {}
    return {term: val / norm for term, val in raw_weights.items()}


def cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    """Exact cosine similarity clamped to [0.0, 1.0] for non-negative TF-IDF vectors."""
    if not vec_a or not vec_b:
        return 0.0
    # Iterate over the smaller vector for O(min(|A|, |B|)) speed
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = sum(val * vec_b.get(term, 0.0) for term, val in vec_a.items())
    norm_a = math.sqrt(sum(val * val for val in vec_a.values()))
    norm_b = math.sqrt(sum(val * val for val in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    sim = dot / (norm_a * norm_b)
    return max(0.0, min(1.0, sim))


def compute_similarity_report(
    resume_text: str,
    job_text: str,
    background_corpus: list[str] | None = None,
) -> dict[str, Any]:
    """Compute exact TF-IDF cosine similarity and top contributing/missing keyphrases."""
    res_tokens = tokenize(resume_text)
    job_tokens = tokenize(job_text)
    corpus_tokens = [res_tokens, job_tokens]
    if background_corpus:
        for doc in background_corpus:
            if doc and doc.strip():
                corpus_tokens.append(tokenize(doc))

    idf = build_idf(corpus_tokens)
    res_vec = compute_tfidf_vector(res_tokens, idf)
    job_vec = compute_tfidf_vector(job_tokens, idf)
    cos_sim = cosine_similarity(res_vec, job_vec)

    # Top shared contributing terms (product of weights)
    shared = []
    for term in set(res_vec) & set(job_vec):
        contribution = res_vec[term] * job_vec[term]
        shared.append((term.replace("_", " "), round(contribution, 4)))
    shared.sort(key=lambda x: x[1], reverse=True)

    # Top high-weight JD terms absent from resume
    missing_terms = []
    for term, weight in job_vec.items():
        if term not in res_vec:
            missing_terms.append((term.replace("_", " "), round(weight, 4)))
    missing_terms.sort(key=lambda x: x[1], reverse=True)

    return {
        "cosine_similarity": round(cos_sim, 4),
        "similarity_percent": round(cos_sim * 100.0, 1),
        "corpus_size": len(corpus_tokens),
        "vocabulary_size": len(idf),
        "shared_terms": [{"term": t, "weight": w} for t, w in shared[:14]],
        "missing_terms": [{"term": t, "weight": w} for t, w in missing_terms[:12]],
    }


# ---------------------------------------------------------------------------
# 6. Structured Skill Extractor & Gap Analyzer
# ---------------------------------------------------------------------------

def extract_skills(text: str) -> dict[str, Any]:
    """Extract canonical skills and synonym matches grouped by category."""
    if not text:
        return {"skills": [], "by_category": {}, "matched_synonyms": {}}

    found_canonical: set[str] = set()
    matched_synonyms: dict[str, str] = {}
    for raw_term, canonical, pattern in _SKILL_PATTERNS:
        if canonical in found_canonical:
            continue
        if pattern.search(text):
            found_canonical.add(canonical)
            if raw_term.lower() != canonical.lower():
                matched_synonyms[raw_term] = canonical

    by_category: dict[str, list[str]] = defaultdict(list)
    for skill in sorted(found_canonical):
        by_category[ALL_SKILLS[skill]].append(skill)

    ordered_categories = {
        cat: by_category[cat] for cat in SKILL_TAXONOMY if cat in by_category
    }
    return {
        "skills": sorted(found_canonical),
        "by_category": ordered_categories,
        "matched_synonyms": matched_synonyms,
    }


def _split_jd_required_preferred(job_text: str) -> tuple[str, str]:
    """Heuristic split of Job Description into required vs preferred/bonus sections."""
    lines = (job_text or "").splitlines()
    required_lines: list[str] = []
    preferred_lines: list[str] = []
    in_preferred = False
    pref_markers = ("nice to have", "nice-to-have", "preferred", "bonus", "good to have", "plus:", "optional")
    req_markers = ("required", "must have", "must-have", "qualifications", "responsibilities", "requirements", "what you'll do")

    for line in lines:
        low = line.strip().lower()
        if any(m in low for m in pref_markers) and len(low) < 60:
            in_preferred = True
            preferred_lines.append(line)
            continue
        if any(m in low for m in req_markers) and len(low) < 60:
            in_preferred = False
            required_lines.append(line)
            continue
        if in_preferred:
            preferred_lines.append(line)
        else:
            required_lines.append(line)

    return "\n".join(required_lines), "\n".join(preferred_lines)


def analyze_skill_gaps(resume_text: str, job_text: str) -> dict[str, Any]:
    """Compare resume skills against JD skills with weighted coverage & priority."""
    res_data = extract_skills(resume_text)
    req_text, pref_text = _split_jd_required_preferred(job_text)
    req_skills = set(extract_skills(req_text)["skills"])
    pref_skills = set(extract_skills(pref_text)["skills"]) - req_skills
    job_all = req_skills | pref_skills
    res_all = set(res_data["skills"])

    matched = sorted(res_all & job_all)
    missing_required = sorted(req_skills - res_all)
    missing_preferred = sorted(pref_skills - res_all)
    missing = sorted(job_all - res_all)
    bonus = sorted(res_all - job_all)

    # Weighted coverage: category weight * (1.0 if required else 0.55 if preferred)
    total_weight = 0.0
    earned_weight = 0.0
    for sk in job_all:
        cat_w = CATEGORY_WEIGHTS.get(ALL_SKILLS.get(sk, ""), 1.0)
        tier_w = 1.0 if sk in req_skills else 0.55
        w = cat_w * tier_w
        total_weight += w
        if sk in res_all:
            earned_weight += w

    coverage_pct = round((earned_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0

    # Category-level breakdown
    category_breakdown: list[dict[str, Any]] = []
    for cat in SKILL_TAXONOMY:
        cat_job = sorted(s for s in job_all if ALL_SKILLS.get(s) == cat)
        if not cat_job:
            continue
        cat_matched = [s for s in cat_job if s in res_all]
        cat_missing = [s for s in cat_job if s not in res_all]
        pct = round((len(cat_matched) / len(cat_job)) * 100.0, 1)
        category_breakdown.append(
            {
                "category": cat,
                "required_count": len(cat_job),
                "matched_count": len(cat_matched),
                "missing_count": len(cat_missing),
                "coverage_percent": pct,
                "matched": cat_matched,
                "missing": cat_missing,
            }
        )

    def _pack(skills: list[str], extra_status: str = "") -> list[dict[str, Any]]:
        out = []
        for s in skills:
            importance = "required" if s in req_skills else ("preferred" if s in pref_skills else "bonus")
            out.append(
                {
                    "name": s,
                    "category": ALL_SKILLS.get(s, "Other"),
                    "importance": extra_status or importance,
                }
            )
        return out

    return {
        "coverage_percent": coverage_pct,
        "total_jd_skills": len(job_all),
        "total_resume_skills": len(res_all),
        "matched_count": len(matched),
        "missing_count": len(missing),
        "bonus_count": len(bonus),
        "matched_skills": _pack(matched),
        "missing_skills": _pack(missing),
        "missing_required": missing_required,
        "missing_preferred": missing_preferred,
        "bonus_skills": _pack(bonus, "bonus"),
        "synonym_normalizations": res_data["matched_synonyms"],
        "category_breakdown": category_breakdown,
    }


# ---------------------------------------------------------------------------
# 7. ATS Readiness & STAR Bullet Impact Scorer
# ---------------------------------------------------------------------------

def _extract_bullets(resume_text: str) -> list[str]:
    """Extract experience/project bullet statements from resume text."""
    bullets: list[str] = []
    for raw_line in (resume_text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        is_bullet = bool(re.match(r"^(?:[-*•●▪▸►‣◦]|\d+[.)])\s+", line))
        clean = re.sub(r"^(?:[-*•●▪▸►‣◦]|\d+[.)])\s+", "", line).strip()
        words = clean.split()
        if is_bullet and len(words) >= 5:
            bullets.append(clean)
        elif not is_bullet and len(words) >= 10 and not clean.endswith(":"):
            # Skip obvious contact lines or section headers
            if "@" in clean or "http" in clean.lower():
                continue
            bullets.append(clean)
    return bullets[:25]


def _score_bullet(bullet: str) -> dict[str, Any]:
    """Evaluate a single bullet point against the STAR (Situation, Task, Action, Result) rubric."""
    low = bullet.lower().strip()
    words = re.findall(r"[a-zA-Z0-9\-\+]+", bullet)
    first_word = words[0].lower() if words else ""
    first_two = " ".join(w.lower() for w in words[:2]) if len(words) >= 2 else ""

    strong_verb = ""
    if first_word in STRONG_ACTION_VERBS:
        strong_verb = first_word
    else:
        for w in words[:4]:
            if w.lower() in STRONG_ACTION_VERBS:
                strong_verb = w.lower()
                break

    weak_found = ""
    for phrase in WEAK_PHRASES:
        if re.search(rf"(?<![a-z]){re.escape(phrase)}(?![a-z])", low):
            weak_found = phrase
            break

    metrics = [m.group(0).strip() for m in METRIC_REGEX.finditer(bullet)]
    has_metric = len(metrics) > 0
    has_context = len(words) >= 10 and bool(
        re.search(r"\b(?:by|for|with|using|across|through|to|from|into|resulting|reducing|improving|increasing)\b", low)
    )

    score = 30
    tips: list[str] = []

    if strong_verb:
        score += 25
    elif weak_found:
        score -= 10
        tips.append(f'Replace weak phrase "{weak_found}" with a strong verb (e.g., Engineered, Automated, Reduced).')
    else:
        tips.append("Start with a decisive action verb (e.g., Architected, Deployed, Accelerated).")

    if has_metric:
        score += 30
    else:
        tips.append("Quantify the Result using %, ₹/$, latency, users, or scale (e.g., 'cutting latency by 38%').")

    if has_context:
        score += 10
    else:
        tips.append("Add brief Situation/Task context (stack used, team size, or problem solved).")

    if 12 <= len(words) <= 32:
        score += 5
    elif len(words) > 38:
        score -= 5
        tips.append("Trim to 15–30 words for fast recruiter scannability.")
    elif len(words) < 9:
        tips.append("Expand with outcome or technical scope.")

    if weak_found and strong_verb:
        score -= 8

    score = max(0, min(100, score))
    if score >= 75:
        tier = "strong"
    elif score >= 50:
        tier = "moderate"
    else:
        tier = "weak"

    if not tips:
        tips.append("Strong STAR bullet — clearly states Action, technical context, and measurable Result.")

    return {
        "text": bullet,
        "score": score,
        "tier": tier,
        "word_count": len(words),
        "action_verb": strong_verb or None,
        "weak_phrase": weak_found or None,
        "metrics": metrics[:4],
        "has_metric": has_metric,
        "tip": tips[0],
    }


def _count_syllables(word: str) -> int:
    word = word.lower()
    word = re.sub(r"[^a-z]", "", word)
    if not word:
        return 0
    if len(word) <= 3:
        return 1
    word = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", word)
    word = re.sub(r"^y", "", word)
    groups = re.findall(r"[aeiouy]{1,2}", word)
    return max(1, len(groups))


def _readability_score(text: str) -> float:
    """Compute Flesch Reading Ease approximation clamped to [0, 100]."""
    words = re.findall(r"[a-zA-Z]+", text or "")
    if not words:
        return 0.0
    sentences = [s for s in re.split(r"[.!?\n]+", text or "") if len(s.split()) >= 3]
    n_sent = max(1, len(sentences))
    n_words = len(words)
    n_syllables = sum(_count_syllables(w) for w in words)
    fre = 206.835 - 1.015 * (n_words / n_sent) - 84.6 * (n_syllables / n_words)
    return round(max(0.0, min(100.0, fre)), 1)


def score_ats_and_star(resume_text: str) -> dict[str, Any]:
    """Audit resume for ATS compatibility, completeness, and STAR bullet impact."""
    text = resume_text or ""
    low = text.lower()
    words = re.findall(r"\b\w+\b", text)
    word_count = len(words)

    # 1. Contact info checks
    has_email = bool(re.search(r"[\w\.\+\-]+@[\w\-]+\.[\w\.\-]+", text))
    has_phone = bool(re.search(r"(?:\+?\d[\d\s\-\(\)]{8,15}\d)", text))
    has_link = bool(re.search(r"(?:linkedin\.com|github\.com|gitlab\.com|portfolio|https?://)", low))
    contact_points = (8 if has_email else 0) + (6 if has_phone else 0) + (6 if has_link else 0)

    # 2. Section completeness
    sections_found: dict[str, bool] = {}
    for section, kws in SECTION_KEYWORDS.items():
        sections_found[section] = any(
            re.search(rf"(?<![a-z]){re.escape(kw)}(?![a-z])", low) for kw in kws
        )
    section_count = sum(1 for v in sections_found.values() if v)
    section_points = round((section_count / len(SECTION_KEYWORDS)) * 25.0, 1)

    # 3. Word count sweet spot (ideal: 250–850 words)
    if 250 <= word_count <= 850:
        length_points = 15.0
        length_status = "optimal"
    elif 150 <= word_count < 250 or 850 < word_count <= 1150:
        length_points = 10.0
        length_status = "acceptable"
    elif 80 <= word_count < 150:
        length_points = 5.0
        length_status = "too_short"
    else:
        length_points = 3.0 if word_count < 80 else 7.0
        length_status = "too_short" if word_count < 80 else "too_long"

    # 4. Readability & formatting hygiene (no non-ASCII clutter / balanced bullets)
    readability = _readability_score(text)
    if 35 <= readability <= 75:
        readability_points = 10.0
    elif 20 <= readability < 35 or 75 < readability <= 88:
        readability_points = 7.0
    else:
        readability_points = 4.0

    # 5. STAR Bullets & Quantified Metrics
    raw_bullets = _extract_bullets(text)
    bullet_results = [_score_bullet(b) for b in raw_bullets]
    if bullet_results:
        star_avg = sum(b["score"] for b in bullet_results) / len(bullet_results)
        quantified_count = sum(1 for b in bullet_results if b["has_metric"])
        strong_count = sum(1 for b in bullet_results if b["tier"] == "strong")
        moderate_count = sum(1 for b in bullet_results if b["tier"] == "moderate")
        weak_count = sum(1 for b in bullet_results if b["tier"] == "weak")
        quantified_ratio = quantified_count / len(bullet_results)
    else:
        star_avg = 25.0
        quantified_count = 0
        strong_count = 0
        moderate_count = 0
        weak_count = 0
        quantified_ratio = 0.0

    metric_points = min(20.0, round(quantified_ratio * 24.0, 1))
    action_points = min(10.0, round((star_avg / 100.0) * 10.0, 1))

    ats_score = round(
        max(0.0, min(100.0, contact_points + section_points + length_points + readability_points + metric_points + action_points)),
        1,
    )

    checks = [
        {"label": "Email Address", "passed": has_email, "detail": "Detected" if has_email else "Missing email address"},
        {"label": "Phone Number", "passed": has_phone, "detail": "Detected" if has_phone else "Missing phone number"},
        {"label": "Portfolio / LinkedIn / GitHub", "passed": has_link, "detail": "Link found" if has_link else "Add GitHub/LinkedIn URL"},
        {"label": "Core Sections Present", "passed": section_count >= 4, "detail": f"{section_count}/{len(SECTION_KEYWORDS)} sections detected"},
        {"label": "Optimal Word Count (250–850)", "passed": 250 <= word_count <= 850, "detail": f"{word_count} words ({length_status.replace('_', ' ')})"},
        {"label": "Quantified Metrics", "passed": quantified_count >= 3, "detail": f"{quantified_count}/{len(bullet_results)} bullets contain metrics"},
        {"label": "Readability Balance", "passed": 35 <= readability <= 75, "detail": f"Flesch index {readability}"},
    ]

    return {
        "ats_score": ats_score,
        "star_score": round(star_avg, 1),
        "word_count": word_count,
        "length_status": length_status,
        "readability_score": readability,
        "contact": {
            "email": has_email,
            "phone": has_phone,
            "link": has_link,
        },
        "sections": sections_found,
        "section_count": section_count,
        "checks": checks,
        "bullet_summary": {
            "total": len(bullet_results),
            "strong": strong_count,
            "moderate": moderate_count,
            "weak": weak_count,
            "quantified": quantified_count,
            "quantified_percent": round(quantified_ratio * 100.0, 1),
        },
        "bullets": bullet_results,
    }


# ---------------------------------------------------------------------------
# 8. Personalized Upskilling Roadmap Generator
# ---------------------------------------------------------------------------

def build_upskilling_roadmap(missing_skills: list[dict[str, Any]], jd_title: str = "") -> list[dict[str, Any]]:
    """Generate prioritized, actionable learning milestones for each missing skill."""
    roadmap: list[dict[str, Any]] = []
    # Sort required before preferred, then by category weight descending
    ordered = sorted(
        missing_skills,
        key=lambda s: (
            0 if s.get("importance") == "required" else 1,
            -CATEGORY_WEIGHTS.get(s.get("category", ""), 1.0),
            s.get("name", ""),
        ),
    )

    for idx, item in enumerate(ordered[:12], start=1):
        name = item["name"]
        cat = item.get("category", "Tools & Platforms")
        importance = item.get("importance", "required")
        difficulty, hours, project_idea = SPECIFIC_SKILL_GUIDES.get(
            name, CATEGORY_DEFAULTS.get(cat, ("Intermediate", 16, "Build a portfolio mini-project demonstrating this skill."))
        )

        if importance == "required" and idx <= 4:
            priority = "Critical"
        elif importance == "required":
            priority = "High"
        else:
            priority = "Medium"

        role_ctx = f" for {jd_title}" if jd_title else ""
        roadmap.append(
            {
                "step": idx,
                "skill": name,
                "category": cat,
                "priority": priority,
                "importance": importance,
                "difficulty": difficulty,
                "estimated_hours": hours,
                "why_it_matters": f"Listed as a {importance} competency in {cat}{role_ctx}.",
                "action_plan": project_idea,
            }
        )
    return roadmap


# ---------------------------------------------------------------------------
# 9. Composite Match Score & Full Analysis Pipeline
# ---------------------------------------------------------------------------

SCORE_WEIGHTS = {
    "skill_coverage": 0.42,
    "tfidf_similarity": 0.28,
    "ats_readiness": 0.18,
    "star_impact": 0.12,
}


def get_match_tier(score: float) -> str:
    if score >= 76:
        return "Strong Match"
    if score >= 60:
        return "Good Match"
    if score >= 45:
        return "Moderate Match"
    return "Needs Work"


def analyze_resume_against_jd(
    resume_text: str,
    job_text: str,
    *,
    job_title: str = "",
    candidate_name: str = "",
    background_corpus: list[str] | None = None,
) -> dict[str, Any]:
    """Run end-to-end semantic matching, skill-gap, ATS, STAR, and roadmap analysis."""
    similarity = compute_similarity_report(resume_text, job_text, background_corpus=background_corpus)
    skills = analyze_skill_gaps(resume_text, job_text)
    ats = score_ats_and_star(resume_text)
    roadmap = build_upskilling_roadmap(skills["missing_skills"], jd_title=job_title)

    composite = (
        SCORE_WEIGHTS["skill_coverage"] * skills["coverage_percent"]
        + SCORE_WEIGHTS["tfidf_similarity"] * similarity["similarity_percent"]
        + SCORE_WEIGHTS["ats_readiness"] * ats["ats_score"]
        + SCORE_WEIGHTS["star_impact"] * ats["star_score"]
    )
    composite_score = round(max(0.0, min(100.0, composite)), 1)
    tier = get_match_tier(composite_score)

    # Concise recruiter-style executive summary
    top_missing = [s["name"] for s in skills["missing_skills"][:3]]
    if top_missing:
        gap_note = f"Priority gaps to close: {', '.join(top_missing)}."
    else:
        gap_note = "Zero skill gaps detected against the target job description."

    summary_text = (
        f"{candidate_name or 'Candidate'} achieves a {composite_score}% ({tier}) composite fit"
        f"{f' for {job_title}' if job_title else ''}, covering {skills['matched_count']}/"
        f"{skills['total_jd_skills']} target skills ({skills['coverage_percent']}% weighted) with "
        f"{similarity['similarity_percent']}% TF-IDF cosine similarity and {ats['ats_score']}% ATS readiness. "
        f"{gap_note}"
    )

    return {
        "candidate_name": candidate_name,
        "job_title": job_title,
        "composite_score": composite_score,
        "match_tier": tier,
        "weights": SCORE_WEIGHTS,
        "breakdown": {
            "skill_coverage": skills["coverage_percent"],
            "tfidf_similarity": similarity["similarity_percent"],
            "ats_readiness": ats["ats_score"],
            "star_impact": ats["star_score"],
        },
        "summary": summary_text,
        "nlp_stats": {
            "resume": preprocess_summary(resume_text),
            "job": preprocess_summary(job_text),
        },
        "similarity": similarity,
        "skills": skills,
        "ats": ats,
        "roadmap": roadmap,
    }


def rank_candidates_for_jd(
    job: dict[str, Any],
    resumes: list[dict[str, Any]],
) -> dict[str, Any]:
    """Rank all candidate resumes for a single Job Description using shared corpus IDF."""
    job_text = f"{job.get('title', '')}\n{job.get('description', '')}"
    all_resume_texts = [r.get("content", "") for r in resumes]

    ranked: list[dict[str, Any]] = []
    for idx, res in enumerate(resumes):
        # Use all OTHER resumes as background corpus for realistic IDF weighting
        bg = [t for j, t in enumerate(all_resume_texts) if j != idx]
        analysis = analyze_resume_against_jd(
            res.get("content", ""),
            job_text,
            job_title=job.get("title", ""),
            candidate_name=res.get("candidate_name", ""),
            background_corpus=bg,
        )
        ranked.append(
            {
                "resume_id": res.get("id"),
                "candidate_name": res.get("candidate_name", "Unknown"),
                "target_role": res.get("target_role", ""),
                "experience_years": res.get("experience_years", 0),
                "location": res.get("location", ""),
                "composite_score": analysis["composite_score"],
                "match_tier": analysis["match_tier"],
                "breakdown": analysis["breakdown"],
                "matched_count": analysis["skills"]["matched_count"],
                "total_jd_skills": analysis["skills"]["total_jd_skills"],
                "missing_count": analysis["skills"]["missing_count"],
                "top_matched": [s["name"] for s in analysis["skills"]["matched_skills"][:5]],
                "top_gaps": [s["name"] for s in analysis["skills"]["missing_skills"][:4]],
                "quantified_bullets": analysis["ats"]["bullet_summary"]["quantified"],
                "total_bullets": analysis["ats"]["bullet_summary"]["total"],
                "summary": analysis["summary"],
            }
        )

    ranked.sort(key=lambda r: (r["composite_score"], r["breakdown"]["skill_coverage"]), reverse=True)
    for rank_num, item in enumerate(ranked, start=1):
        item["rank"] = rank_num

    return {
        "job_id": job.get("id"),
        "job_title": job.get("title", ""),
        "company": job.get("company", ""),
        "candidate_count": len(ranked),
        "avg_score": round(sum(r["composite_score"] for r in ranked) / len(ranked), 1) if ranked else 0.0,
        "top_candidate": ranked[0]["candidate_name"] if ranked else None,
        "leaderboard": ranked,
    }


def get_taxonomy_summary() -> dict[str, Any]:
    """Return structured taxonomy & synonym dictionary stats for API and UI."""
    return {
        "total_skills": len(ALL_SKILLS),
        "total_synonyms": len(SKILL_SYNONYMS),
        "category_count": len(SKILL_TAXONOMY),
        "categories": [
            {"name": cat, "count": len(skills), "skills": skills}
            for cat, skills in SKILL_TAXONOMY.items()
        ],
        "sample_synonyms": dict(sorted(SKILL_SYNONYMS.items())[:40]),
    }
