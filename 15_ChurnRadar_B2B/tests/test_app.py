"""Tests for ChurnRadar B2B."""
import unittest
from app import engine
class ChurnTests(unittest.TestCase):
    def test_risk_ordering(self):
        hi=engine.score_account({"usage_drop_pct":70,"support_tickets_30d":6,"nps":2,"days_since_login":25,"failed_payments":1,"mrr_inr":50000})
        lo=engine.score_account({"usage_drop_pct":2,"support_tickets_30d":0,"nps":10,"days_since_login":1,"failed_payments":0,"mrr_inr":50000})
        self.assertGreater(hi["churn_prob_pct"],lo["churn_prob_pct"])
        self.assertEqual(hi["tier"],"CRITICAL")
if __name__=="__main__": unittest.main()
