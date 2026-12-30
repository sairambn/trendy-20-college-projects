# FinShield FraudAI — Project Report & Viva Handbook

## 1. Abstract
Digital payment fraud causes massive financial losses globally through account takeover, card-testing bots, and cross-border velocity attacks. **FinShield FraudAI** is an explainable, real-time fraud scoring and investigation platform built with Python 3, SQLite, and an offline executive dashboard. It fuses robust statistical spend outliers (Modified Z-score using MAD), Haversine great-circle travel velocity, rolling burst detection, device/VPN signals, and merchant-category risk into a calibrated 0–100 score. An interactive ROC/AUC evaluation lab lets analysts and viva examiners tune decision thresholds in real time and observe exact precision–recall and cost-savings tradeoffs.

## 2. Problem Statement
Static rule engines generate excessive false positives that irritate genuine customers, while deep neural networks lack interpretable reason codes required for banking compliance and dispute resolution. A transparent ensemble combining spatio-temporal physics, robust statistics, and cost-sensitive threshold tuning is essential.

## 3. Existing vs Proposed System
| Feature | Static Threshold Rules | FinShield FraudAI (Proposed) |
|---|---|---|
| Spend Outliers | Fixed global cap | Personalized MAD Modified Z-score per customer |
| Geo-Location Check | Country mismatch only | Haversine velocity (km/h) between consecutive txns |
| Decision Output | Pass/Fail | 4-tier: `APPROVE`, `STEP_UP_OTP`, `MANUAL_REVIEW`, `BLOCK` |
| Threshold Optimization | Hardcoded | Live interactive ROC curve, AUC & business cost lab |
| Explainability | Opaque | Exact point-level reason codes |

## 4. Core Algorithms & Mathematical Formulas
1. **Haversine Distance**:
   $$a = \sin^2\!\left(\frac{\Delta\phi}{2}\right) + \cos\phi_1\cos\phi_2\sin^2\!\left(\frac{\Delta\lambda}{2}\right),\quad d = 2R\arcsin(\sqrt{a})$$
   where $R = 6371\text{ km}$. Travel velocity $v = d / \Delta t$.
2. **Modified Z-Score (Iglewicz–Hoaglin)**:
   $$M_i = \frac{0.6745\,(x_i - \tilde{x})}{\text{MAD}},\quad \text{MAD} = \text{median}(|x_j - \tilde{x}|)$$
3. **Calibrated Probability**: Logistic transformation of weighted ensemble points.
4. **ROC & Trapezoidal AUC**: $\text{AUC} = \sum_{k} \frac{(\text{TPR}_k + \text{TPR}_{k-1})}{2}(\text{FPR}_k - \text{FPR}_{k-1})$.

## 5. System Architecture
```text
[Analyst Browser Dashboard (SVG ROC/Scatter + Live Simulator)]
                        │ REST JSON
                        ▼
[Python ThreadingHTTPServer (app/server.py)]
   ├── Haversine Impossible-Travel Engine
   ├── MAD Modified Z-Score Calculator
   ├── Velocity / Device / MCC Risk Ensemble
   └── Dynamic Threshold, Confusion Matrix & AUC Evaluator
                        │ Parameterized SQL
                        ▼
[SQLite (data/finshield.db): customers, transactions, investigation_cases, audit_logs]
```

## 6. Database Schema
- `customers`: historical baseline spend, median/MAD, home geo coordinates, risk tier.
- `transactions`: amount, merchant/MCC, geo lat/lon, timestamp, device/VPN flags, ensemble score, risk tier, ground truth, review status.
- `investigation_cases` & `audit_logs`: analyst actions, notes, timestamps.

## 7. Testing & Results
Verified via `python -m unittest discover -s tests` (**OK**): Haversine distance accuracy, impossible-travel detection, MAD Z-score stability, ensemble scoring tiers, ROC/AUC bounds in `[0,1]`, SQLite CRUD, and live HTTP API tests.

## 8. Conclusion & Future Scope
FinShield FraudAI delivers production-style payment fraud analytics, interpretable reason codes, and interactive threshold economics without external dependencies. Future upgrades include graph-ring mule detection, Kafka streaming ingestion, and Isolation Forest/XGBoost model comparison.

## 9. References (IEEE Format)
1. B. Iglewicz and D. Hoaglin, *How to Detect and Handle Outliers*, ASQC Quality Press, 1993.
2. T. Fawcett, "An introduction to ROC analysis," *Pattern Recognition Letters*, vol. 27, no. 8, 2006.
3. A. Dal Pozzolo et al., "Calibrating probability with undersampling for unbalanced classification," *IEEE SSCI*, 2015.

## 10. 15 Viva Questions & Answers
1. **Why use Modified Z-score (MAD) instead of standard Z-score?** Mean and std are skewed by past fraud spikes; median and MAD stay robust to outliers.
2. **What is the constant 0.6745?** It scales MAD so it equals standard deviation for a normal distribution ($\Phi^{-1}(0.75) \approx 0.6745$).
3. **What is impossible travel?** Two transactions occurring geographically farther apart than commercial air travel permits ($\sim900\text{ km/h}$) within the elapsed time.
4. **How does Haversine differ from Euclidean distance?** Haversine computes curved great-circle distance on Earth's sphere using latitude and longitude.
5. **What is card testing?** Attackers submit rapid micro-amount transactions (`₹1–₹50`) to verify stolen card validity before large purchases.
6. **Why use a 4-tier decision instead of binary block?** `STEP_UP_OTP` stops fraud while minimizing customer friction on borderline transactions.
7. **What does AUC-ROC measure?** Probability that a randomly chosen fraudulent transaction receives a higher risk score than a genuine one.
8. **Why is Accuracy misleading in fraud detection?** Fraud is heavily imbalanced (<1% of txns); predicting "always genuine" yields 99% accuracy yet catches zero fraud.
9. **What happens when the threshold decreases?** Recall increases (more fraud caught), but False Positives (customer friction) also rise.
10. **What is a False Positive friction cost?** Lost revenue and trust when a legitimate customer's card is declined.
11. **How is auditability handled?** Every analyst review action writes an immutable entry to `audit_logs`.
12. **What is MCC risk weighting?** High-liquidation merchant categories (crypto, wire transfer, gift cards) carry elevated baseline risk.
13. **How are probabilities calibrated?** Raw ensemble points are passed through a monotonic logistic sigmoid function.
14. **Why SQLite WAL/parameterized queries?** Prevents SQL injection and supports concurrent dashboard reads cleanly.
15. **How would you deploy at bank scale?** Move scoring to stateless microservices behind Kafka/Redis feature store for sub-50ms p99 latency.
