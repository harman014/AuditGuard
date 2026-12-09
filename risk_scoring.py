"""Transparent, deterministic risk scoring for transaction review prioritisation.

This module computes a 0–100 explainable risk score by combining policy risk
points (from breached rules) with behavioural control signals.  Every input into
the score is visible and exportable for audit justification.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from typing import Callable


def add_risk_scoring(df: pd.DataFrame) -> pd.DataFrame:
    """Add behavioural control signals and an explainable 0-100 review score.

    The final risk score is the clipped sum of:
      - policy_risk_points: total points from breached policy rules
      - control_points: weighted sum of behavioural control flags

    Control flags and their point weights:
      - High-value transaction (>=$2,500): +25
      - Missing/pending approval: +20
      - Weekend transaction: +10
      - Statistical isolation forest anomaly: +15
      - Employee amount deviation (>= 3x employee average): +15
      - Possible duplicate transaction: +20
      - Possible split transaction (>= $2,500 aggregate, individual < $2,500): +25
      - Rare merchant (<= 2 transactions in dataset): +5

    Risk levels:
      - Low:        0 – 19
      - Moderate:   20 – 44
      - High:       45 – 69
      - Critical:   70 – 100
    """
    result = df.copy()
    result["Date"] = pd.to_datetime(result["Date"])

    # Monitoring control signals
    result["flag_amount_over_limit"] = result["Amount_USD"] > 2500
    result["flag_weekend"] = result["Date"].apply(lambda d: pd.to_datetime(d).weekday() >= 5)
    result["flag_approval_missing"] = result["Approval_Status"].isin(["Pending", "Rejected"])

    # Statistical anomaly detection (use precomputed columns or IsolationForest if available, else MAD fallback)
    if "is_isolation_anomaly" not in result.columns or "anomaly_score" not in result.columns:
        try:
            from sklearn.ensemble import IsolationForest

            clf = IsolationForest(contamination=0.05, random_state=42)
            X = result[["Amount_USD"]].fillna(0)
            clf.fit(X)
            scores = clf.decision_function(X)
            result["is_isolation_anomaly"] = clf.predict(X) == -1
            result["anomaly_score"] = -scores
        except ImportError:
            amounts = result["Amount_USD"].fillna(0).astype(float)
            median = float(amounts.median())
            mad = float(np.median(np.abs(amounts - median))) or float(amounts.std(ddof=0)) or 1.0
            robust_z = np.abs(amounts - median) / (1.4826 * mad if mad else 1.0)
            threshold = float(np.quantile(robust_z, 0.95)) if len(amounts) > 1 else float("inf")
            result["anomaly_score"] = robust_z
            result["is_isolation_anomaly"] = (robust_z >= threshold) & (robust_z > 2.5) if len(amounts) > 1 else False

    # Employee‑average deviation signal
    employee_average = result.groupby("Employee_ID")["Amount_USD"].transform("mean").replace(0, np.nan)
    result["flag_employee_amount_deviation"] = result["Amount_USD"] >= (employee_average * 3)
    result["flag_employee_amount_deviation"] = result["flag_employee_amount_deviation"].fillna(False)

    # Duplicate detection (same employee, date, merchant, amount)
    duplicate_keys = ["Employee_ID", "Date", "Merchant", "Amount_USD"]
    result["flag_possible_duplicate"] = result.duplicated(duplicate_keys, keep=False)

    # Split-transaction detection (same employee, date, merchant; multiple rows;
    # individual amount < $2,500 but aggregate >= $2,500)
    split_keys = ["Employee_ID", "Date", "Merchant", "Category"]
    grouped_total = result.groupby(split_keys)["Amount_USD"].transform("sum")
    grouped_count = result.groupby(split_keys)["Amount_USD"].transform("size")
    result["flag_possible_split"] = (
        (grouped_count >= 2)
        & (result["Amount_USD"] < 2500)
        & (grouped_total >= 2500)
    )

    # Rare merchant (appears <= 2 times in the dataset)
    merchant_count = result.groupby("Merchant")["Merchant"].transform("size")
    result["flag_rare_merchant"] = merchant_count <= 2

    # ── Control point aggregation ──────────────────────────────────────
    control_points = (
        result["flag_amount_over_limit"].astype(int) * 25
        + result["flag_approval_missing"].astype(int) * 20
        + result["flag_weekend"].astype(int) * 10
        + result["is_isolation_anomaly"].astype(int) * 15
        + result["flag_employee_amount_deviation"].astype(int) * 15
        + result["flag_possible_duplicate"].astype(int) * 20
        + result["flag_possible_split"].astype(int) * 25
        + result["flag_rare_merchant"].astype(int) * 5
    )
    result["control_risk_points"] = control_points

    # ── Total risk score (policy + control), clipped at 100 ─────────────
    result["risk_score"] = (result["policy_risk_points"] + control_points).clip(upper=100).astype(int)
    result["risk_level"] = pd.cut(
        result["risk_score"],
        bins=[-1, 19, 44, 69, 100],
        labels=["Low", "Moderate", "High", "Critical"],
    ).astype(str)

    # ── Explanation of risk drivers ────────────────────────────────────
    def reasons(record: pd.Series) -> str:
        drivers: list[str] = []
        if record.get("policy_reasons"):
            drivers.append(str(record["policy_reasons"]))

        labels: list[tuple[str, str]] = [
            ("flag_amount_over_limit", "High-value transaction review threshold exceeded"),
            ("flag_approval_missing", "Approval is pending or rejected"),
            ("flag_weekend", "Weekend transaction"),
            ("is_isolation_anomaly", "Statistical amount anomaly"),
            ("flag_employee_amount_deviation", "Amount is at least 3× the employee average"),
            ("flag_possible_duplicate", "Possible duplicate transaction"),
            ("flag_possible_split", "Possible split transaction"),
            ("flag_rare_merchant", "Rare merchant"),
        ]
        drivers.extend(label for column, label in labels if bool(record.get(column)))
        return "; ".join(drivers)

    result["risk_drivers"] = result.apply(reasons, axis=1)

    # ── Flagging threshold ─────────────────────────────────────────────
    # A transaction is considered "flagged" when its risk score reaches 20 or above
    # (captures Moderate and above, excluding only Low‑risk items).
    result["is_flagged"] = result["risk_score"] >= 20

    return result