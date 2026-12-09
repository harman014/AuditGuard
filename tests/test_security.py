import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import api_server
import case_repository


class SecurityTests(unittest.TestCase):
    def setUp(self) -> None:
        api_server._rate_limit_buckets.clear()
        self.client = TestClient(api_server.app)

    def test_security_headers_are_set_on_responses(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
        self.assertIn("frame-ancestors 'none'", resp.headers.get("Content-Security-Policy", ""))

    def test_production_mode_fails_closed_without_api_key(self):
        with patch.dict(os.environ, {"ENVIRONMENT": "production"}, clear=False):
            with patch("api_server.get_setting", side_effect=lambda k, d="": "production" if k == "ENVIRONMENT" else ""):
                resp = self.client.get("/api/v1/policy")
                self.assertEqual(resp.status_code, 503)

    def test_rate_limiter_blocks_excessive_requests(self):
        with patch.object(api_server, "RATE_LIMIT_MAX_REQUESTS", 3):
            for _ in range(3):
                self.assertEqual(self.client.get("/health").status_code, 200)
            blocked = self.client.get("/health")
            self.assertEqual(blocked.status_code, 429)
            self.assertEqual(blocked.headers.get("Retry-After"), str(api_server.RATE_LIMIT_WINDOW_SECONDS))

    def test_evidence_magic_byte_validation_blocks_spoofed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "magic.db"
            ev_dir = Path(tmp) / "evidence"
            case_repository.initialize_database(db_path)
            case = case_repository.create_case(
                {"Transaction_ID": "TX-MAGIC", "risk_score": 50, "risk_level": "High", "risk_drivers": "Test"},
                actor="Tester",
                db_path=db_path,
            )
            # PE executable disguised as .pdf
            with self.assertRaises(ValueError):
                case_repository.add_evidence(
                    case["case_id"],
                    filename="invoice.pdf",
                    content=b"MZ\x90\x00fake-exe",
                    mime_type="application/pdf",
                    actor="Tester",
                    db_path=db_path,
                    evidence_dir=ev_dir,
                )
            # Valid PDF header passes
            saved = case_repository.add_evidence(
                case["case_id"],
                filename="invoice.pdf",
                content=b"%PDF-1.4\n%valid",
                mime_type="application/pdf",
                actor="Tester",
                db_path=db_path,
                evidence_dir=ev_dir,
            )
            self.assertTrue(case_repository.verify_evidence_integrity(saved, evidence_dir=ev_dir))


if __name__ == "__main__":
    unittest.main()
