"""Tests for DisasterAlert Net."""
import unittest
from app import engine
class DisasterTests(unittest.TestCase):
    def test_dijkstra_and_risk(self):
        r=engine.dijkstra_safe_route("Z1","Z10","flood")
        self.assertEqual(r["path"][0],"Z1"); self.assertEqual(r["path"][-1],"Z10")
        rk=engine.hazard_risk_score(180,90,130,5.5)
        self.assertEqual(rk["level"],"RED_EVACUATE")
if __name__=="__main__": unittest.main()
