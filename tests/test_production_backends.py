import os
import unittest
from unittest.mock import MagicMock, patch

import case_repository
import runtime_config


class ProductionBackendTests(unittest.TestCase):
    def test_default_deployment_status_uses_local_fallbacks(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch("runtime_config.has_streamlit_oidc_secrets", return_value=False):
                status = runtime_config.get_deployment_status()
                self.assertEqual(status["database"], "SQLite (Local)")
                self.assertEqual(status["storage"], "Local Filesystem")
                self.assertEqual(status["auth"], "Demo Mode")
                self.assertFalse(status["is_production_ready"])

    def test_production_deployment_status_when_all_configured(self):
        env = {
            "DATABASE_URL": "postgresql://user:pass@localhost:5432/bia",
            "S3_BUCKET": "audit-evidence-prod",
            "OIDC_ISSUER": "https://idp.example.com",
            "OIDC_CLIENT_ID": "bia-sentinel",
        }
        with patch.dict(os.environ, env, clear=True):
            status = runtime_config.get_deployment_status()
            self.assertEqual(status["database"], "PostgreSQL")
            self.assertEqual(status["storage"], "Amazon S3")
            self.assertEqual(status["auth"], "OIDC")
            self.assertTrue(status["is_production_ready"])
            self.assertEqual(status["missing"], [])

    def test_postgres_sql_placeholder_translation(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"case_id": "CASE-1"}
        mock_conn.cursor.return_value = mock_cursor

        with patch("case_repository._active_database_url", return_value="postgresql://user:pass@localhost/bia"):
            with patch("case_repository._connect_postgres", return_value=(mock_conn, True)):
                session = case_repository._DBSession()
                row = session.fetchone("SELECT * FROM cases WHERE case_id = ?", ("CASE-1",))
                self.assertEqual(row, {"case_id": "CASE-1"})
                mock_cursor.execute.assert_called_once_with("SELECT * FROM cases WHERE case_id = %s", ("CASE-1",))
                session.close()

    def test_s3_evidence_upload_and_integrity_check(self):
        mock_s3 = MagicMock()
        stored = {}

        def fake_put_object(**kwargs):
            stored[kwargs["Key"]] = kwargs["Body"]

        def fake_get_object(**kwargs):
            body = MagicMock()
            body.read.return_value = stored[kwargs["Key"]]
            return {"Body": body}

        mock_s3.put_object.side_effect = fake_put_object
        mock_s3.get_object.side_effect = fake_get_object

        s3_cfg = {"bucket": "audit-bucket", "prefix": "evidence", "region": "us-east-1", "endpoint_url": ""}
        with patch("case_repository._active_s3_config", return_value=s3_cfg):
            with patch("case_repository._get_s3_client", return_value=mock_s3):
                with patch("case_repository.get_case", return_value={"case_id": "CASE-1"}):
                    with patch("case_repository._connect") as mock_connect:
                        session = MagicMock()
                        session.fetchone.return_value = {
                            "evidence_id": "EVD-123",
                            "case_id": "CASE-1",
                            "original_filename": "doc.txt",
                            "stored_filename": "evidence/CASE-1/EVD-123_doc.txt",
                            "sha256": "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824",
                        }
                        mock_connect.return_value = session
                        ev = case_repository.add_evidence(
                            "CASE-1",
                            filename="doc.txt",
                            content=b"hello",
                            mime_type="text/plain",
                            actor="Auditor",
                        )
                        self.assertTrue(mock_s3.put_object.called)
                        # Put object under the returned key to verify read_evidence & integrity
                        key = list(stored.keys())[0]
                        ev["stored_filename"] = key
                        self.assertTrue(case_repository.verify_evidence_integrity(ev))


if __name__ == "__main__":
    unittest.main()
