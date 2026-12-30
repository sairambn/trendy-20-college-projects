"""Tests for PromptBench LLM."""
import unittest
from app import engine
class PromptTests(unittest.TestCase):
    def test_grounded_vs_hallucinated(self):
        good=engine.evaluate_response("q","Chennai solar microgrid 22% IRR","Chennai solar microgrid 22% IRR","Chennai solar microgrid 22% IRR")
        bad=engine.evaluate_response("q","Chennai solar microgrid","Mars colony launched rockets purple","Chennai solar microgrid")
        self.assertGreater(good["rubric_score"],bad["rubric_score"])
        self.assertLess(good["hallucination_risk_pct"],bad["hallucination_risk_pct"])
if __name__=="__main__": unittest.main()
