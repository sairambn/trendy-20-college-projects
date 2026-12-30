"""Tests for MedChain RxGuard."""
import os, tempfile, unittest
from app import db, engine
class MedTests(unittest.TestCase):
    def test_major_ddi_and_renal(self):
        r=engine.check_prescription(["warfarin","aspirin","amoxicillin","metformin"],["penicillin"],70,25)
        self.assertIn(r["status"],("HIGH_RISK","UNSAFE"))
        self.assertGreaterEqual(r["alert_count"],2)
        safe=engine.check_prescription(["paracetamol","pantoprazole"])
        self.assertEqual(safe["status"],"SAFE")
    def test_db(self):
        with tempfile.TemporaryDirectory() as t:
            p=os.path.join(t,"m.db"); db.init_db(p)
            self.assertGreaterEqual(len(db.list_rx(p)),4)
if __name__=="__main__": unittest.main()
