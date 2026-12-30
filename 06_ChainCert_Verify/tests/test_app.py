"""Automated tests for ChainCert Verify."""
from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.request

from app import db, engine, server


class ChainCertTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "test.db")
        db.init_db(self.db_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_merkle_and_pow(self) -> None:
        root1 = engine.compute_merkle_root(["a", "b", "c"])
        root2 = engine.compute_merkle_root(["a", "b", "d"])
        self.assertNotEqual(root1, root2)
        blk = engine.mine_block(1, "0" * 64, [{"cert_id": "C1", "student_name": "A", "roll_number": "1", "cgpa": 9.0}], difficulty=2)
        self.assertTrue(blk["block_hash"].startswith("00"))

    def test_seed_chain_valid_and_tamper_detected(self) -> None:
        blocks, by_block = db.get_chain_data(self.db_path)
        audit = engine.verify_chain(blocks, by_block)
        self.assertTrue(audit["chain_valid"])
        self.assertGreaterEqual(len(blocks), 4)
        tampered = db.tamper_certificate("CERT-2026-1001", 9.99, self.db_path)
        self.assertFalse(tampered["valid"])
        self.assertEqual(tampered["status"], "TAMPERED")
        repaired = db.repair_certificate_hash("CERT-2026-1001", self.db_path)
        self.assertTrue(repaired["valid"])

    def test_qr_matrix(self) -> None:
        m = engine.make_qr_matrix("CHAINCERT:TEST")
        self.assertEqual(len(m), 21)
        self.assertEqual(m[0][0], 1)

    def test_http_api(self) -> None:
        srv = server.create_server("127.0.0.1", 0, self.db_path)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/api/dashboard") as r:
                dash = json.loads(r.read().decode())
                self.assertTrue(dash["chain_valid"])
            payload = json.dumps({"student_name": "Neha Rao", "roll_number": "22CSE999", "cgpa": 8.9, "difficulty": 2}).encode()
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/issue", data=payload, headers={"Content-Type": "application/json"}, method="POST")
            with opener.open(req) as r:
                issued = json.loads(r.read().decode())
                self.assertTrue(issued["block"]["block_hash"].startswith("00"))
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
