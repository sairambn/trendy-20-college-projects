"""Tests for LearnLoop SM2."""
import unittest
from app import engine
class LearnTests(unittest.TestCase):
    def test_sm2_and_bkt(self):
        r1=engine.sm2_update(0,1,2.5,5)
        self.assertEqual(r1["reps"],1); self.assertEqual(r1["interval_days"],1)
        r2=engine.sm2_update(1,1,r1["ease"],4)
        self.assertEqual(r2["interval_days"],6)
        r_fail=engine.sm2_update(3,15,2.5,1)
        self.assertEqual(r_fail["reps"],0); self.assertEqual(r_fail["interval_days"],1)
        p1=engine.bkt_update(0.3,True); self.assertGreater(p1,0.3)
        p0=engine.bkt_update(0.7,False); self.assertLess(p0,0.7)
if __name__=="__main__": unittest.main()
