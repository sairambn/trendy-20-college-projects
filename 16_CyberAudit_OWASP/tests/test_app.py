"""Tests for CyberAudit OWASP."""
import unittest
from app import engine
class CyberTests(unittest.TestCase):
    def test_sast_and_cvss(self):
        r=engine.scan_code('cursor.execute(f"SELECT {u}")\nhashlib.md5(x)\neval(y)')
        self.assertGreaterEqual(r["finding_count"],3)
        c=engine.cvss31_score()
        self.assertGreaterEqual(c["base_score"],9.0)
        self.assertEqual(c["severity"],"CRITICAL")
if __name__=="__main__": unittest.main()
