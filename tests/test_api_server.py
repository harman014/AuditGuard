import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import api_server
import case_repository


class ApiServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(api_server.app)

    def test_health_and_policy_endpoints(self):
        root_resp = self.client.get("/")
        self.assertEqual(root_resp.status_code, 200)
        self.assertIn("AuditGuard", root_resp.text)

        docs_resp = self.client.get("/docs")
        self.assertEqual(docs_resp.status_code, 404)
        openapi_resp = self.client.get("/openapi.json")
        self.assertEqual(openapi_resp.status_code, 404)

        health_resp = self.client.get("/health")
        self.assertEqual(health_resp.status_code, 200)
        self.assertEqual(health_resp.json()["status"], "ok")

        policy_resp = self.client.get("/api/v1/policy")
        self.assertEqual(policy_resp.status_code, 200)
        body = policy_resp.json()
        self.assertEqual(body["policy_version"], "T&E-2026.1")
        self.assertEqual(len(body["rules"]), 5)

    def test_api_key_enforcement_when_app_access_key_is_set(self):
        with patch.dict(os.environ, {"APP_ACCESS_KEY": "secret-pass-123"}):
            unauth = self.client.get("/api/v1/policy")
            self.assertEqual(unauth.status_code, 401)

            auth = self.client.get("/api/v1/policy", headers={"X-API-Key": "secret-pass-123"})
            self.assertEqual(auth.status_code, 200)

    def test_analyze_transactions_endpoint(self):
        payload = {
            "transactions": [
                {
                    "Transaction_ID": "TX-API-1",
                    "Employee_ID": "E10",
                    "Department": "Sales",
                    "Date": "2026-03-07",
                    "Category": "Meal",
                    "Amount_USD": 120.0,
                    "Merchant": "Bistro",
                    "Approval_Status": "Pending",
                    "Description": "Weekend dinner",
                }
            ],
            "contamination": 0.05,
        }
        resp = self.client.post("/api/v1/analyze", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["summary"]["total"], 1)
        self.assertEqual(data["summary"]["flagged"], 1)
        self.assertEqual(data["transactions"][0]["policy_rule_ids"], "TNE-001")

    def test_cases_and_evidence_lifecycle_via_api(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "api_test.db"
            ev_dir = Path(tmp) / "api_evidence"

            with (
                patch("api_server.create_case", side_effect=lambda tx, actor: case_repository.create_case(tx, actor, db_path=db_path)),
                patch("api_server.list_cases", side_effect=lambda: case_repository.list_cases(db_path=db_path)),
                patch("api_server.get_case", side_effect=lambda cid: case_repository.get_case(cid, db_path=db_path)),
                patch(
                    "api_server.update_case",
                    side_effect=lambda cid, **kw: case_repository.update_case(cid, db_path=db_path, **kw),
                ),
                patch(
                    "api_server.add_evidence",
                    side_effect=lambda cid, **kw: case_repository.add_evidence(cid, db_path=db_path, evidence_dir=ev_dir, **kw),
                ),
                patch("api_server.list_evidence", side_effect=lambda cid: case_repository.list_evidence(cid, db_path=db_path)),
                patch("api_server.list_audit_events", side_effect=lambda cid: case_repository.list_audit_events(cid, db_path=db_path)),
                patch(
                    "api_server.verify_evidence_integrity",
                    side_effect=lambda ev: case_repository.verify_evidence_integrity(ev, evidence_dir=ev_dir),
                ),
            ):
                created = self.client.post(
                    "/api/v1/cases",
                    json={"transaction": {"Transaction_ID": "TX-C1", "risk_score": 60, "risk_level": "High", "risk_drivers": "Meal cap"}, "actor": "API Tester"},
                )
                self.assertEqual(created.status_code, 201)
                case_id = created.json()["case_id"]

                listed = self.client.get("/api/v1/cases")
                self.assertEqual(listed.status_code, 200)
                self.assertEqual(listed.json()["count"], 1)

                updated = self.client.patch(
                    f"/api/v1/cases/{case_id}",
                    json={
                        "status": "In Review",
                        "assigned_to": "Auditor 1",
                        "due_date": "2026-04-01",
                        "disposition": "Checking receipt",
                        "remediation_action": "Follow up",
                        "actor": "API Tester",
                    },
                )
                self.assertEqual(updated.status_code, 200)
                self.assertEqual(updated.json()["status"], "In Review")

                ev_resp = self.client.post(
                    f"/api/v1/cases/{case_id}/evidence?actor=API%20Tester",
                    files={"file": ("receipt.txt", b"Receipt content", "text/plain")},
                )
                self.assertEqual(ev_resp.status_code, 201)
                ev_id = ev_resp.json()["evidence_id"]

                verify_resp = self.client.get(f"/api/v1/cases/{case_id}/evidence/{ev_id}/verify")
                self.assertEqual(verify_resp.status_code, 200)
                self.assertTrue(verify_resp.json()["verified"])


if __name__ == "__main__":
    unittest.main()
