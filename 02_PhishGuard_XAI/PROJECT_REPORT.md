# PhishGuard XAI — Project Report & Viva Handbook

## 1. Abstract
Phishing remains the leading initial-access vector in modern cyberattacks, evolving from simple spoofed links to Unicode Internationalized Domain Name (IDN) homograph attacks, brand typosquatting, and AI-assisted smishing lures. **PhishGuard XAI** is an offline-capable, explainable phishing detection system built on Python 3, SQLite, and a zero-dependency SOC dashboard. It combines lexical/structural URL heuristics, Cyrillic/Greek confusable skeleton normalization, Levenshtein edit-distance brand comparison, Shannon entropy scoring, email header/content inspection, and a calibrated sigmoid risk scorer. Every verdict includes transparent per-feature contribution bars, MITRE ATT&CK mappings, and remediation playbooks, validated against a labeled benchmark dataset via automated confusion-matrix evaluation.

## 2. Problem Statement
Conventional blocklists fail against newly registered zero-day phishing domains, while opaque black-box ML classifiers do not explain *why* a URL was blocked—reducing analyst trust during incident response and academic evaluation. Students, SMBs, and SOC analysts need a lightweight, interpretable, zero-install detection platform capable of catching visually deceptive homographs and email spoofing in real time.

## 3. Existing vs Proposed System
| Aspect | Existing Blocklist / Black-Box Tools | PhishGuard XAI (Proposed) |
|---|---|---|
| Zero-day URLs | Missed until listed | Caught via lexical, entropy & brand-spoof features |
| Homograph / IDN Attacks | Often bypassed | Confusable Unicode → ASCII skeleton matching |
| Explainability | Binary alert only | Signed XAI feature attribution bars + reason codes |
| Offline Reliability | Requires cloud API keys | 100% offline pure Python + SQLite |
| MITRE Mapping | Absent | Maps alerts to `T1566.001` / `T1566.002` |

## 4. Objectives
1. Extract 20+ structural, lexical, and information-theoretic features from URLs.
2. Detect IDN homographs and typosquatting against 35+ high-value brands.
3. Score email/SMS content for header spoofing, urgency, and credential-harvesting lures.
4. Provide calibrated probability/risk scores (0–100) with human-readable XAI justifications.
5. Maintain persistent SOC scan logs, custom allow/block rules, CSV exports, and benchmark metrics.

## 5. System Architecture
```text
[Analyst / Browser SOC UI (HTML/CSS/JS + Inline SVG)]
                │  HTTP JSON REST (/api/*)
                ▼
[Python ThreadingHTTPServer (app/server.py)]
      ├── URL Feature Extractor & Confusable Skeleton Engine
      ├── Levenshtein Typosquat & Shannon Entropy Calculator
      ├── Email Spoof & Smishing Content Analyzer
      ├── Calibrated Logistic/Sigmoid XAI Scorer
      └── Rule Override & Benchmark Evaluator
                │  Parameterized SQL
                ▼
[SQLite Database (data/phishguard.db: scans, rules)]
```

## 6. Core Algorithms & Mathematical Formulas
1. **Shannon Entropy**: $H(X) = -\sum_{i=1}^{k} p(x_i)\log_2 p(x_i)$. High entropy ($>3.8$ bits/char) flags obfuscated/DGA domains and tokens.
2. **Levenshtein Edit Distance**: Dynamic programming distance $D(a,b)$ measuring minimum single-character insertions, deletions, or substitutions between the registered domain stem and protected brand names. Normalized similarity: $S = 1 - \frac{D(a,b)}{\max(|a|,|b|)}$.
3. **Confusable Skeleton Mapping**: Maps Cyrillic/Greek lookalike code points (e.g., `а` U+0430 → `a`, `р` U+0440 → `p`) and punycode (`xn--`) back to ASCII before brand matching.
4. **Logistic Risk Calibration**: $P(\text{phish}) = \sigma(z) = \frac{1}{1 + e^{-z}}$, mapped to 0–100 risk score with signed feature weights for additive explainability.
5. **Evaluation Metrics**: Accuracy $= \frac{TP+TN}{N}$, Precision $= \frac{TP}{TP+FP}$, Recall $= \frac{TP}{TP+FN}$, $F_1 = \frac{2PR}{P+R}$.

## 7. Database Schema
- `scans`: `id`, `scan_type`, `target`, `risk_score`, `verdict`, `confidence`, `ground_truth`, `features_json`, `attributions_json`, `mitre_tags_json`, `remediation_json`, `created_at`
- `rules`: `id`, `rule_type` (`allow`/`block`), `pattern`, `note`, `created_at`

## 8. Modules Description
- `app/engine.py`: URL parser, homograph detector, Levenshtein matcher, Shannon entropy, email analyzer, sigmoid XAI scorer, MITRE tagger.
- `app/db.py`: SQLite schema initialization, 16 labeled seed scans, parameterized CRUD, benchmark aggregation.
- `app/server.py`: REST API router, CSV formula-injection sanitizer, static SPA server.
- `static/`: SOC dark dashboard, interactive URL/Email scanners, SVG gauge & confusion matrix.

## 9. Testing & Verification
Automated test suite `tests/test_app.py` verifies homograph detection, Levenshtein distance accuracy, entropy computation, email spoofing flags, DB persistence, and live HTTP API round-trips on an ephemeral port (`python -m unittest discover -s tests` → **OK**).

## 10. Conclusion & Future Scope
PhishGuard XAI demonstrates how transparent, mathematically grounded cybersecurity analytics can detect sophisticated phishing attacks without cloud dependencies or black-box opacity. Future work includes browser-extension integration, WHOIS domain-age enrichment, TLS certificate chain inspection, and fine-tuned transformer email classifiers.

## 11. References (IEEE Format)
1. A. Aljofey et al., "An effective phishing detection model based on character level convolutional neural network from URL," *Electronics*, vol. 9, no. 9, 2020.
2. C. E. Shannon, "A mathematical theory of communication," *Bell System Technical Journal*, vol. 27, 1948.
3. MITRE Corporation, "ATT&CK Enterprise Technique T1566: Phishing," https://attack.mitre.org/techniques/T1566/.
4. Unicode Technical Standard #39, "Unicode Security Mechanisms — Confusable Characters," Unicode Consortium.

## 12. 15 Viva Questions & Answers
1. **What is an IDN homograph attack?** Substituting ASCII characters with visually identical Cyrillic/Greek Unicode letters (e.g., `pаypal.com`) to deceive users.
2. **How does punycode relate to homographs?** Browsers encode non-ASCII domains with the `xn--` ACE prefix; decoding and mapping to an ASCII skeleton exposes spoofing.
3. **Why use Shannon entropy in URL detection?** Legitimate domains use low-entropy dictionary words; random DGA or obfuscated query strings show high entropy.
4. **How does Levenshtein distance catch typosquatting?** It counts minimum edits (insert, delete, substitute) between a candidate domain and protected brands (e.g., `paypa1` vs `paypal`, distance = 1).
5. **What is the advantage of XAI over black-box models?** Analysts see exact signed feature contributions, aiding incident triage, reducing alert fatigue, and meeting audit requirements.
6. **Explain the sigmoid function.** $\sigma(z) = 1/(1+e^{-z})$ smoothly maps raw weighted log-odds scores into a calibrated probability between 0 and 1.
7. **Which MITRE ATT&CK techniques are mapped?** `T1566.001` (Spearphishing Attachment/Email lures) and `T1566.002` (Spearphishing Link).
8. **Why prefer Recall alongside Precision?** Missing a real phishing link (False Negative) can cause account takeover, so high Recall is critical while keeping False Positives manageable.
9. **How is CSV formula injection prevented?** Prefixing cells starting with `=`, `+`, `-`, or `@` with a single quote (`'`) before export.
10. **What email signals flag spoofing?** Mismatched `From` vs `Reply-To` domains, urgency language, OTP/password harvesting phrases, and embedded suspicious links.
11. **How does allowlist/blocklist precedence work?** Explicit analyst rules override heuristic scoring for known internal domains or confirmed threat indicators.
12. **Why choose SQLite here?** Serverless, zero-config ACID persistence stored inside `data/phishguard.db` ensures instant offline demos.
13. **What is the time complexity of Levenshtein distance?** $O(m \cdot n)$ where $m, n$ are string lengths — instantaneous for domain stems.
14. **How would you scale this for an enterprise?** Place it behind a reverse proxy/queue worker, switch SQLite to PostgreSQL, and add async DNS/WHOIS lookups.
15. **What is a limitation of lexical-only detection?** Compromised legitimate domains (`https://good-site.com/phish`) have benign domain features; combining URL path analysis and content inspection mitigates this.
