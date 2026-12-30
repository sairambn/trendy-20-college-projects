"""Tests for HireFair ATS."""
import unittest
from app import engine
class FairTests(unittest.TestCase):
    def test_bias_and_di(self):
        j=engine.audit_jd("Looking for a coding ninja rockstar")
        self.assertGreaterEqual(j["flag_count"],2)
        bad=engine.disparate_impact_audit([{"group":"A","applicants":100,"selected":50},{"group":"B","applicants":100,"selected":20}])
        self.assertFalse(bad["passes_four_fifths"])
if __name__=="__main__": unittest.main()
