"""Tests for LegalMind ClauseAI."""
import unittest
from app import engine
class LegalTests(unittest.TestCase):
    def test_high_risk_and_safe(self):
        hi=engine.analyze_contract("unlimited liability, automatically renew, work made for hire, shall not compete")
        self.assertGreaterEqual(hi["risk_score"],60)
        lo=engine.analyze_contract(engine.TEMPLATES["mutual_nda"])
        self.assertLess(lo["risk_score"],20)
if __name__=="__main__": unittest.main()
