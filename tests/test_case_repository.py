import tempfile
import unittest
from datetime import date
from pathlib import Path

from case_repository import add_evidence, create_case, get_case, list_audit_events, list_evidence, update_case, verify_evidence_integrity


class CaseRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "cases.db"
        self.evidence_dir = Path(self.temp_dir.name) / "evidence"
        self.transaction = {"Transaction_ID": "TX-001", "policy_version": "T&E-2026.1", "policy_rule_ids": "TNE-001", "risk_score": 65, "risk_level": "High", "risk_drivers": "Meal cap exceeded"}

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_case_lifecycle_records_custody_history(self):
        case = create_case(self.transaction, "Auditor A", self.db_path)
        duplicate = create_case(self.transaction, "Auditor B", self.db_path)
        self.assertEqual(case["case_id"], duplicate["case_id"])
        updated = update_case(case["case_id"], status="In Review", assigned_to="Manager B", due_date=date(2026, 8, 20), disposition="Under investigation", remediation_action="Obtain approval evidence", actor="Auditor A", db_path=self.db_path)
        self.assertEqual(updated["status"], "In Review")
        self.assertEqual(get_case(case["case_id"], self.db_path)["assigned_to"], "Manager B")
        evidence = add_evidence(case["case_id"], filename="receipt?.pdf", content=b"%PDF-1.4\nreceipt-data", mime_type="application/pdf", actor="Manager B", db_path=self.db_path, evidence_dir=self.evidence_dir)
        self.assertEqual(evidence["original_filename"], "receipt_.pdf")
        self.assertEqual(len(list_evidence(case["case_id"], self.db_path)), 1)
        self.assertEqual(len(list_audit_events(case["case_id"], self.db_path)), 3)
        self.assertTrue(verify_evidence_integrity(evidence, self.evidence_dir))


if __name__ == "__main__":
    unittest.main()
