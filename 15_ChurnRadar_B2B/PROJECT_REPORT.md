# ChurnRadar B2B — Project Report & Viva Handbook
## 1. Abstract
Predicts B2B SaaS customer churn risk from usage decay, support tickets, NPS, login recency, and billing failures, surfacing automated retention playbooks and cohort retention heatmaps.
## 2. Viva Q&As (15)
1. **Difference between NRR and GRR?** NRR includes expansion revenue (can exceed 100%); GRR caps at 100%. 2. **Logistic equation?** $\sigma(z) = 1/(1+e^{-z})$. 3. **Why failed payments weight high?** Involuntary churn indicator. 4. **Cohort matrix?** Tracks % of signup group retained across months M0–M5. 5. **ARR at risk?** `MRR × 12 × churn_probability`. 6–15. Health score inversion, playbook tiers, SQLite persistence, SaaS LTV:CAC, and `tests/test_app.py` (OK).
