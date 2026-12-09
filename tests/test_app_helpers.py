import tempfile
import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

import case_repository
from streamlit_app import df_to_csv_bytes, redact_for_ai


class AppHelperTests(unittest.TestCase):
    def test_ai_payload_excludes_employee_identifier_and_redacts_contact_details(self):
        payload = redact_for_ai({
            "Transaction_ID": "TX-1",
            "Employee_ID": "E-9001",
            "Description": "Contact jane@example.com or +1 (415) 555-0199",
            "Amount_USD": 80,
        })
        self.assertNotIn("Employee_ID", payload)
        self.assertNotIn("jane@example.com", payload["Description"])
        self.assertNotIn("415", payload["Description"])

    def test_csv_export_neutralises_formula_injection(self):
        df = pd.DataFrame([{"Description": "=CMD('calc')", "Amount": 100}])
        exported = df_to_csv_bytes(df).decode("utf-8")
        self.assertIn("'=CMD('calc')", exported)

    def test_evidence_rejects_disallowed_extension_and_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "sec.db"
            ev_dir = Path(tmp) / "evidence"
            case_repository.initialize_database(db_path)
            case = case_repository.create_case(
                {"Transaction_ID": "TX-SEC", "risk_score": 50, "risk_level": "High", "risk_drivers": "Test"},
                actor="Tester",
                db_path=db_path,
            )
            with self.assertRaises(ValueError):
                case_repository.add_evidence(
                    case["case_id"],
                    filename="malware.exe",
                    content=b"MZ",
                    mime_type="application/octet-stream",
                    actor="Tester",
                    db_path=db_path,
                    evidence_dir=ev_dir,
                )
            with self.assertRaises(ValueError):
                case_repository.read_evidence({"stored_filename": "../../secret.txt"}, evidence_dir=ev_dir)

    def test_streamlit_app_renders_and_generates_findings_without_errors(self):
        app_path = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")
        at = AppTest.from_file(app_path, default_timeout=30)
        at.run()
        self.assertEqual(len(at.exception), 0, f"App raised exception on load: {at.exception}")

        # Trigger "Generate Audit Finding" to exercise POLICY_TEXT and build_audit_workpaper_pdf
        generate_buttons = [b for b in at.button if b.label == "Generate Audit Finding"]
        self.assertTrue(generate_buttons, "Expected 'Generate Audit Finding' button to be rendered")
        generate_buttons[0].click().run()
        self.assertEqual(len(at.exception), 0, f"App raised exception after generating finding: {at.exception}")


if __name__ == "__main__":
    unittest.main()
