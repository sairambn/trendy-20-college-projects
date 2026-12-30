# LearnLoop SM2 — Project Report & Viva Handbook
## 1. Abstract
LearnLoop SM2 personalizes exam prep by pairing the SuperMemo-2 scheduling algorithm with Bayesian Knowledge Tracing (BKT) to maximize long-term retention per minute studied.
## 2. Viva Q&As (15)
1. **What is SM-2?** Spaced repetition algorithm adjusting interval and easiness factor (EF) based on recall quality (0–5).
2. **Minimum EF?** Clamped to `1.3` to prevent interval collapse.
3. **What if quality < 3?** Resets `reps = 0` and `interval = 1 day`.
4. **What is BKT?** Hidden Markov Model estimating latent mastery $P(L_t)$ using slip, guess, and learn-transition parameters.
5. **Difference between slip and guess?** Slip = knew it yet answered wrong; Guess = didn't know yet answered right.
6. **What is Ebbinghaus curve?** $R(t) = e^{-t/S}$ showing exponential memory decay without review.
7. **Deck ordering?** Sorted ascending by mastery so weakest concepts appear first.
8. **First two intervals for good recall?** `1 day`, then `6 days`, then `interval * EF`.
9. **Why SQLite?** Stores learner progress offline.
10. **Future scope?** Half-life regression (Duolingo style) + quiz PDF import.
11–15. Standard EdTech architecture, UX accessibility, latency $O(1)$ per review, REST design, and unit test verification (`tests/test_app.py` OK).
