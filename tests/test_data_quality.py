import unittest

import pandas as pd

from data_quality import infer_column_mapping, standardise_transactions


class DataQualityTests(unittest.TestCase):
    def test_aliases_are_mapped_and_normalised(self):
        raw = pd.DataFrame([{
            "Claim ID": "C-1", "Employee": "E-1", "Cost Center": "Risk", "Expense Date": "2026-01-01",
            "Expense Type": "Meal", "Amount": "52.50", "Vendor": "Cafe", "Status": "Approved", "Memo": "Lunch",
        }])
        result, report = standardise_transactions(raw, infer_column_mapping(raw.columns.tolist()))
        self.assertTrue(report.is_valid)
        self.assertEqual(result.loc[0, "Amount_USD"], 52.5)
        self.assertEqual(result.loc[0, "Transaction_ID"], "C-1")

    def test_invalid_rows_block_analysis(self):
        raw = pd.DataFrame([{
            "Transaction_ID": "C-1", "Employee_ID": "E-1", "Department": "Risk", "Date": "not a date",
            "Category": "Meal", "Amount_USD": -1, "Merchant": "Cafe", "Approval_Status": "Approved",
        }])
        result, report = standardise_transactions(raw, infer_column_mapping(raw.columns.tolist()))
        self.assertFalse(report.is_valid)
        self.assertTrue(any("invalid Date" in error for error in report.errors))
        self.assertTrue(any("negative Amount_USD" in error for error in report.errors))

    def test_duplicate_mappings_block_analysis(self):
        raw = pd.DataFrame({"shared": ["value"]})
        mapping = {field: "shared" for field in ("Transaction_ID", "Employee_ID", "Department", "Date", "Category", "Amount_USD", "Merchant", "Approval_Status")}
        result, report = standardise_transactions(raw, mapping)
        self.assertFalse(report.is_valid)
        self.assertTrue(any("different source column" in error for error in report.errors))
