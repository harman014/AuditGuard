import unittest

import pandas as pd

from risk_scoring import add_risk_scoring


class RiskScoringTests(unittest.TestCase):
    def test_policy_and_control_drivers_are_explainable(self):
        df = pd.DataFrame([{
            "Transaction_ID": "T1", "Employee_ID": "E1", "Date": "2026-01-03", "Merchant": "Vendor",
            "Category": "Meal", "Amount_USD": 100, "Approval_Status": "Pending", "policy_risk_points": 35,
            "policy_reasons": "Meal cap exceeded", "flag_amount_over_limit": False, "flag_approval_missing": True,
            "flag_weekend": True, "is_isolation_anomaly": False,
        }])
        result = add_risk_scoring(df)
        self.assertGreaterEqual(result.loc[0, "risk_score"], 65)
        self.assertIn("Meal cap exceeded", result.loc[0, "risk_drivers"])
        self.assertIn("Weekend transaction", result.loc[0, "risk_drivers"])


if __name__ == "__main__":
    unittest.main()
