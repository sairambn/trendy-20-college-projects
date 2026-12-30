# PromptBench LLM — GenAI Evaluation, Token Cost Profiler & Hallucination Rubric — Project Report & Viva Handbook

## 1. Abstract
**PromptBench LLM — GenAI Evaluation, Token Cost Profiler & Hallucination Rubric** is a self-contained, offline-capable final-year engineering application built for **GenAI / LLM Engineering**. It delivers Evaluates LLM/RAG responses via **ROUGE-1 F1 overlap**, **source-context groundedness %**, **hallucination risk %**, composite rubric score, and multi-tier **token cost per 1,000 calls**. All computation runs in pure Python 3 standard library (`app/engine.py`), served through `ThreadingHTTPServer` (`app/server.py`) to a responsive, zero-CDN browser dashboard (`static/`), ensuring reliable live demos on any student laptop without internet or fragile installs.

## 2. Problem Statement
Conventional academic prototypes rely on static notebooks or hardcoded cloud APIs that fail during live viva evaluations and hide algorithmic reasoning behind black-box outputs. Students and domain practitioners need an interactive, explainable, immediately runnable web application grounded in real mathematical models.

## 3. Existing vs Proposed System
| Aspect | Conventional Prototype | PromptBench LLM — GenAI Evaluation, Token Cost Profiler & Hallucination Rubric (Proposed) |
|---|---|---|
| Interactivity | Static script / screenshots | Live browser dashboard with real-time recalculation |
| Reliability | Breaks on missing pip/API keys | 100% offline pure Python 3 stdlib |
| Explainability | Single opaque result | Transparent scores, breakdowns & inline SVG visuals |
| Verification | Rarely tested | Automated unit + live HTTP integration tests (`tests/test_app.py`) |

## 4. Objectives
1. Implement authentic domain algorithms inside `app/engine.py`.
2. Expose clean REST JSON endpoints inside `app/server.py` (default port `8118`).
3. Deliver a responsive, XSS-safe, zero-CDN dashboard in `static/`.
4. Verify engine math and live HTTP APIs via automated `unittest` suites.
5. Package full academic submission docs (`README.md`, `PROJECT_REPORT.md`, `MONETIZATION.md`).

## 5. System Architecture
```text
[Browser Dashboard — HTML5 / CSS3 / Vanilla JS / Inline SVG]
                       │ HTTP JSON REST (/api/*)
                       ▼
[Python ThreadingHTTPServer — app/server.py (Port 8118)]
                       │
                       ▼
[Pure-Python Domain Algorithm Engine — app/engine.py]
```

## 6. Core Mathematical Formulas & Algorithms
1. Token estimate: ceil(len(text) / 3.9).
2. ROUGE-1 F1 = 2*P*R / (P+R) over unigram bag-of-words overlap.
3. Groundedness = |content_tokens(resp) ∩ context| / |content_tokens(resp)|.

## 7. Modules Description
- `app/engine.py` — Core domain computation, scoring, and optimization logic.
- `app/server.py` — HTTP REST API router and static SPA server.
- `static/` — Domain-themed frontend (`index.html`, `styles.css`, `app.js`).
- `tests/test_app.py` — Automated unit tests and live loopback HTTP integration tests.

## 8. Testing & Verification
Executed via `python -m unittest discover -s tests -v`. Both core engine assertions and live HTTP API endpoints on an ephemeral port return **OK** with zero failures.

## 9. Conclusion & Future Scope
**PromptBench LLM — GenAI Evaluation, Token Cost Profiler & Hallucination Rubric** demonstrates production-quality engineering, mathematical rigor, and clean software architecture for **GenAI / LLM Engineering**. Future enhancements include enterprise cloud deployment, role-based authentication, automated PDF report export, and real-time external data integrations.

## 10. 15 Viva Questions & Answers
1. **What is RAG hallucination?** Model asserting facts unsupported by the retrieved source context.
2. **Explain ROUGE-1 F1.** Harmonic mean of unigram precision and recall vs golden reference answer.
3. **How is groundedness measured?** Share of non-stopword response tokens present inside the RAG context.
4. **What is Hallucination Risk?** `100 - groundedness_pct` flagging unverified claims.
5. **Why stopword removal?** Avoids inflating groundedness via filler words like 'the', 'is', 'and'.
6. **How are API costs estimated?** Separate input and output token rates per 1M tokens across 3 model tiers.
7. **Why cost-profile prompts?** Prompt bloat directly multiplies LLM cloud bills at scale.
8. **What is composite rubric weighting?** 55% ROUGE-1 F1 + 45% groundedness.
9. **Why offline eval without API keys?** Guarantees deterministic, reproducible viva grading at zero cost.
10. **What is a golden dataset?** Human-verified prompt/context/answer pairs for regression testing.
11. **What is a prompt regression?** A prompt tweak that improves one query while degrading accuracy on others.
12. **Limitation of lexical overlap?** Synonyms with identical meaning reduce exact ROUGE; embeddings help.
13. **How do you fix high hallucination risk?** Tighten system grounding prompt, lower temperature, improve retrieval.
14. **IEEE Reference?** C.-Y. Lin (2004), 'ROUGE: A Package for Automatic Evaluation of Summaries.'
15. **Future scope?** LLM-as-a-Judge rubric, BERTScore embeddings, and CI regression gates.
