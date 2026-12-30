# LegalMind ClauseAI — Project Report & Viva Handbook

## 1. Abstract
Freelancers, startups, and SMEs routinely sign vendor agreements containing predatory clauses without legal review. **LegalMind ClauseAI** automates contract risk auditing using regex-based clause extraction, weighted risk scoring, missing-protection detection, contextual excerpt highlighting, and redline recommendations alongside balanced NDA/MSA counter-templates.

## 2. Problem Statement
Manual legal review is expensive and slow. Keyword search alone lacks severity weighting, redline suggestions, and detection of omitted baseline protections (e.g., missing liability cap).

## 3. Core Algorithms & Scoring
- Case-insensitive regex rule engine (`10` weighted clause classes).
- Contextual window extraction: `±50` characters around matched span.
- Composite risk score clamped to `[0, 100]` (`POSITIVE` clauses such as NDA reduce risk by `-6`).
- Missing protection audit checks NDA, liability cap, governing law, and termination notice.

## 4. Database Schema & Verification
SQLite `audits` table stores saved reviews. Verified via `tests/test_app.py` (unit + live HTTP API **OK**).

## 5. References (IEEE)
1. D. Hendrycks et al., "CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review," *NeurIPS*, 2021.
2. M. Chalkidis et al., "LEGAL-BERT: The Muppets straight out of Law School," *EMNLP*, 2020.

## 6. 15 Viva Questions & Answers
1. **What is uncapped liability?** Financial exposure with no maximum dollar/INR limit.
2. **Why flag auto-renewal?** Prevents unexpected multi-year lock-in without notice.
3. **What is IP carve-out?** Protecting pre-existing background code from work-for-hire assignment.
4. **Why negative weight on NDA?** Mutual confidentiality reduces overall exposure.
5. **What is broad indemnity?** One-sided duty to defend and pay all third-party claims.
6. **What is unilateral termination?** Allowing only one party to cancel without cause or notice.
7. **How are excerpts generated?** Slicing `[match.start()-40 : match.end()+60]` around regex hits.
8. **What missing clauses are audited?** NDA, liability cap, governing law, termination notice.
9. **How is XSS avoided on pasted contracts?** Full HTML escaping before DOM insertion.
10. **Grade thresholds?** `≥65 CRITICAL`, `≥40 HIGH`, `≥20 MODERATE`, `<20 LOW`.
11. **Why include safe templates?** Demonstrates balanced redline drafting.
12. **What is DPDP/GDPR concern?** Data-sharing clauses granting perpetual rights violate privacy laws.
13. **Why regex + heuristic vs LLM offline?** Deterministic, explainable, zero hallucination, works offline.
14. **Ethical disclaimer?** Decision-support aid, not a substitute for licensed legal counsel.
15. **Future scope?** PDF/DOCX extraction, side-by-side diff redlining, and Legal-BERT clause classification.
