# StockIQ Forecast — Project Report & Viva Handbook
## 1. Abstract
StockIQ minimizes inventory carrying and stockout costs using classical operations-research formulas (EOQ, safety stock, ROP), ABC-XYZ segmentation, and exponential smoothing forecasting.
## 2. Viva Q&As (15)
1. **EOQ formula?** $\sqrt{2DS/H}$. 2. **Safety stock formula?** $Z\sigma_d\sqrt{L}$ ($Z=1.65$ for 95%). 3. **ROP?** $\bar{d}L + SS$. 4. **ABC classes?** Pareto cumulative annual value (A≤70%, B≤90%, C>90%). 5. **XYZ classes?** Demand variability CV (<0.2 stable X, <0.4 Y, ≥0.4 volatile Z). 6. **Alpha in smoothing?** Weight placed on most recent observation (0–1). 7. **MAPE?** Mean Absolute Percentage Error. 8. **Days of cover?** `on_hand / daily_demand`. 9. **Stockout vs excess?** Below ROP triggers reorder; above ROP+1.4×EOQ flags overstock. 10. **Storage?** SQLite `skus` table. 11–15. REST API design, scalability, Holt-Winters seasonal extension, supplier lead-time variance, and `tests/test_app.py` (OK).
