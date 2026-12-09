import unittest

from reporting import build_audit_workpaper_pdf


class ReportingTests(unittest.TestCase):
    def test_generates_pdf_workpaper(self):
        report = build_audit_workpaper_pdf(
            [{"Transaction_ID": "TX-1", "finding_text": "## Criteria\nMeal cap: $50 per meal.\n\n## Condition\nClaim was $75."}],
            "T&E-2026.1",
        )
        self.assertTrue(report.startswith(b"%PDF"))
        self.assertGreater(len(report), 1000)


if __name__ == "__main__":
    unittest.main()
