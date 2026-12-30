# ResumeLens NLP — Project Report & Viva Handbook

## 1. Abstract
Modern hiring teams rely on Applicant Tracking Systems (ATS) that reject qualified applicants due to vocabulary mismatches, missing skills, or unquantified bullet points. **ResumeLens NLP** is a zero-dependency semantic resume–job matching and skill-gap analysis platform. It implements a complete pure-Python NLP pipeline—normalization, stopword removal, suffix stemming, unigram/bigram tokenization, TF-IDF vectorization, cosine similarity, synonym-normalized taxonomy extraction (140+ skills), ATS readiness checks, and STAR bullet impact scoring—packaged inside a modern editorial dashboard with batch candidate ranking and upskilling roadmaps.

## 2. Problem Statement
Exact keyword matching overlooks valid synonyms (`k8s` vs `Kubernetes`, `postgres` vs `PostgreSQL`), fails to evaluate bullet-point measurable impact, and gives candidates zero actionable feedback. Recruiters also need transparent, ranked shortlists across multiple resumes for a single job description.

## 3. Existing vs Proposed System
| Aspect | Basic Keyword Matchers | ResumeLens NLP (Proposed) |
|---|---|---|
| Synonym Handling | Misses `js` / `k8s` | Normalized 140+ skill taxonomy |
| Semantic Weighting | Raw word counts | TF-IDF vectors + Cosine Similarity |
| Bullet Quality | Ignored | STAR impact scorer (metrics, action verbs) |
| Candidate Ranking | Manual | Automated batch leaderboard per JD |
| Actionability | Percentage only | Missing-skill upskilling roadmap |

## 4. Core Algorithms & Formulas
1. **TF-IDF Weighting**: $\text{tfidf}(t,d) = \text{tf}(t,d) \cdot \left(\ln\frac{1 + N}{1 + \text{df}(t)} + 1\right)$.
2. **Cosine Similarity**: $\cos(\theta) = \frac{\vec{A}\cdot\vec{B}}{\|\vec{A}\|\|\vec{B}\|}$ scaled to 0–100%.
3. **Weighted Skill Coverage**: Required skills carry higher weight than preferred/bonus skills.
4. **STAR Bullet Impact Score**: Detects leading strong action verbs, quantified metrics (`%`, `$`, `₹`, multipliers, numeric counts), and penalizes weak passive phrases ("helped", "worked on").

## 5. System Architecture
```text
[Editorial Browser SPA (Radial Score Ring + Skill Chips + Ranker)]
                         │ REST JSON
                         ▼
[Python ThreadingHTTPServer (app/server.py)]
   ├── Tokenizer, Stopwords & Suffix Stemmer
   ├── TF-IDF Matrix & Cosine Similarity Engine
   ├── Synonym-Normalized Skill Taxonomy Extractor
   └── ATS Readiness & STAR Bullet Impact Evaluator
                         │ SQLite
                         ▼
[data/resumelens.db: jobs, resumes, analyses]
```

## 6. Testing & Verification
Verified via `python -m unittest discover -s tests` (**OK**): tokenization, synonym mapping, cosine bounds `[0,1]`, skill gap extraction, STAR bullet scoring, candidate ranking order, CRUD persistence, and HTTP API tests.

## 7. Conclusion & Future Scope
ResumeLens NLP pairs classical information-retrieval rigor with practical ATS feedback in a completely offline web app. Future work includes PDF/DOCX binary parsing, dense sentence embeddings, and LLM-assisted bullet rewriting.

## 8. References (IEEE Format)
1. G. Salton and C. Buckley, "Term-weighting approaches in automatic text retrieval," *Information Processing & Management*, vol. 24, no. 5, 1988.
2. C. D. Manning, P. Raghavan, and H. Schütze, *Introduction to Information Retrieval*, Cambridge Univ. Press, 2008.
3. M. F. Porter, "An algorithm for suffix stripping," *Program*, vol. 14, no. 3, 1980.

## 9. 15 Viva Questions & Answers
1. **Why use TF-IDF instead of raw term frequency?** Downweights ubiquitous words and amplifies domain-specific differentiating skills.
2. **Why add +1 smoothing to IDF?** Prevents division by zero and avoids zeroing out terms present in all documents.
3. **What is the range of Cosine Similarity?** `[0, 1]` for non-negative TF-IDF vectors (1 = identical direction).
4. **Why is Cosine Similarity preferred over Euclidean distance for resumes?** It is length-invariant, so longer resumes aren't unfairly penalized or boosted.
5. **What are bigrams?** Two-word consecutive phrases (e.g., `machine learning`, `rest api`) preserving context lost in unigrams.
6. **How does synonym normalization help?** Maps `k8s`→`kubernetes`, `postgres`→`postgresql`, ensuring fair matches.
7. **What is the difference between stemming and lemmatization?** Stemming chops suffixes heuristically; lemmatization maps words to dictionary base forms.
8. **What is the STAR method for bullets?** Situation, Task, Action, Result — quantified impact boosts recruiter attention.
9. **How does Batch Candidate Ranking work?** Scores every stored resume against the selected JD using the composite formula and sorts descending.
10. **What ATS checks are performed?** Contact details, key sections, word-count sweet spot, action verbs, and quantifiable metrics.
11. **How is Required vs Preferred skill weighting applied?** Regex section splitting assigns higher penalty to missing required skills.
12. **What is a false negative in keyword ATS?** Rejecting a strong candidate because they wrote "JS" instead of "JavaScript".
13. **How are XSS risks prevented?** All user-pasted resume/JD text is HTML-escaped before DOM insertion.
14. **Why SQLite?** Instant offline demo persistence with zero external database setup.
15. **How would you upgrade to semantic neural matching?** Replace TF-IDF vectors with sentence-transformer embeddings while retaining exact skill-gap audits.
