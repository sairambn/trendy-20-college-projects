# PromptBench LLM — Project Report & Viva Handbook
## 1. Abstract
Production GenAI teams need quantitative evaluation against hallucination and rising API costs. PromptBench computes ROUGE-1 F1, groundedness %, hallucination risk, and USD cost per 1,000 calls.
## 2. Viva Q&As (15)
1. **ROUGE-1 F1?** Harmonic mean of unigram precision and recall vs reference. 2. **Groundedness?** Fraction of non-stopword answer terms supported by RAG context. 3. **Token approximation?** ~3.9 chars/token heuristic for English text. 4–15. LLM eval suites, regression testing, cost tiering, prompt versioning, and `tests/test_app.py` (OK).
