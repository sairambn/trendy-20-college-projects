# PromptBench LLM — GenAI Evaluation, Token Cost Profiler & Hallucination Rubric

> **Final-Year College Project (GenAI / LLM Engineering)** · Zero external pip/CDN dependencies · Runs 100% offline · Default port `8118`

## Overview
Evaluates LLM/RAG responses via **ROUGE-1 F1 overlap**, **source-context groundedness %**, **hallucination risk %**, composite rubric score, and multi-tier **token cost per 1,000 calls**.

## Quick Start
```bash
start.bat
# Or manually (Python 3.10+)
python -m app.server --port 8118
```
Open **http://127.0.0.1:8118**.

## Testing (Unit + Live HTTP Integration)
```bash
python -m unittest discover -s tests -v
```

## Documentation
- `PROJECT_REPORT.md` — Complete university report + 15 Viva Q&As
- `MONETIZATION.md` — Project Centre pricing & pitch playbook
