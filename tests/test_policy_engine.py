import unittest

import pandas as pd

from policy_engine import POLICY_VERSION, evaluate_dataframe


def transaction(**overrides):
    record = {
        "Category": "Travel",
        "Amount_USD": 100.0,
        "Merchant": "Local Taxi",
        "Approval_Status": "Approved",
        "Description": "Standard travel claim",
    }
    record.update(overrides)
    return record


class PolicyEngineTests(unittest.TestCase):
    def test_each_policy_rule_is_explainable(self):
        df = pd.DataFrame(
            [
                transaction(Category="Meal", Amount_USD=51),
                transaction(Merchant="Hilton", Amount_USD=251),
                transaction(Description="Client dinner including wine"),
                transaction(Category="Hardware", Approval_Status="Pending"),
                transaction(Category="Client Entertainment", Amount_USD=301, Approval_Status="Rejected"),
            ]
        )

        result = evaluate_dataframe(df)

        self.assertEqual(result["policy_rule_ids"].tolist(), ["TNE-001", "TNE-002", "TNE-003", "TNE-004", "TNE-005"])
        self.assertTrue((result["policy_breaches"] == 1).all())
        self.assertTrue((result["policy_version"] == POLICY_VERSION).all())

    def test_compliant_transaction_has_no_breach(self):
        result = evaluate_dataframe(pd.DataFrame([transaction()]))
        self.assertEqual(result.loc[0, "policy_breaches"], 0)
        self.assertEqual(result.loc[0, "policy_reasons"], "")


if __name__ == "__main__":
    unittest.main()
