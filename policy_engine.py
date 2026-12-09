"""Versioned, explainable policy checks for AuditGuard.

Rules are deliberately kept as data plus small, deterministic evaluators.  This
makes it possible to evidence which policy version and control caused an alert,
and later move the definitions to a controlled database or configuration store.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pandas as pd


POLICY_VERSION = "T&E-2026.1"


@dataclass(frozen=True)
class PolicyRule:
    rule_id: str
    title: str
    citation: str
    severity: str
    points: int
    evaluator: Callable[[pd.Series], bool]


def _is_meal_over_cap(record: pd.Series) -> bool:
    return record["Category"] == "Meal" and float(record["Amount_USD"]) > 50


def _is_hotel_over_cap(record: pd.Series) -> bool:
    lodging_merchants = ("hilton", "marriott", "hyatt", "holiday inn", "sheraton")
    merchant = str(record["Merchant"]).lower()
    description = str(record.get("Description", "")).lower()
    is_lodging = any(name in merchant for name in lodging_merchants) or "hotel" in description
    return is_lodging and float(record["Amount_USD"]) > 250


def _contains_alcohol(record: pd.Series) -> bool:
    alcohol_terms = ("alcohol", "wine", "beer", "spirits", "liquor")
    description = str(record.get("Description", "")).lower()
    return any(term in description for term in alcohol_terms)


def _hardware_not_preapproved(record: pd.Series) -> bool:
    return record["Category"] == "Hardware" and record["Approval_Status"] != "Approved"


def _entertainment_not_preapproved(record: pd.Series) -> bool:
    return (
        record["Category"] == "Client Entertainment"
        and float(record["Amount_USD"]) > 300
        and record["Approval_Status"] != "Approved"
    )


POLICY_RULES: tuple[PolicyRule, ...] = (
    PolicyRule(
        "TNE-001",
        "Meal cap exceeded",
        "Meal cap: $50 per meal.",
        "High",
        45,
        _is_meal_over_cap,
    ),
    PolicyRule(
        "TNE-002",
        "Hotel cap exceeded",
        "Hotel cap: $250 per night.",
        "High",
        45,
        _is_hotel_over_cap,
    ),
    PolicyRule(
        "TNE-003",
        "Alcohol expense claimed",
        "Alcohol: strictly prohibited on expense claims.",
        "Critical",
        70,
        _contains_alcohol,
    ),
    PolicyRule(
        "TNE-004",
        "Hardware without pre-approval",
        "Hardware purchases require pre-approval.",
        "High",
        45,
        _hardware_not_preapproved,
    ),
    PolicyRule(
        "TNE-005",
        "Client entertainment without pre-approval",
        "Client entertainment must be pre-approved for amounts exceeding $300.",
        "High",
        45,
        _entertainment_not_preapproved,
    ),
)

POLICY_TEXT = f"Policy Version: {POLICY_VERSION}\n" + "\n".join(
    f"- {rule.rule_id} ({rule.severity}): {rule.citation}" for rule in POLICY_RULES
)


def evaluate_policy(record: pd.Series) -> list[dict[str, object]]:
    """Return all policy breaches for one transaction with evidence metadata.

    Iterates over the active POLICY_RULES and collects those whose evaluator
    returns True for the given record.  Each returned breach includes the rule
    ID, title, citation, severity, and point value for risk scoring.
    """
    breaches: list[dict[str, object]] = []
    for rule in POLICY_RULES:
        if rule.evaluator(record):
            breaches.append(
                {
                    "rule_id": rule.rule_id,
                    "title": rule.title,
                    "citation": rule.citation,
                    "severity": rule.severity,
                    "points": rule.points,
                }
            )
    return breaches


def evaluate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Add durable, human-readable policy evidence columns to a dataframe.

    For every row, evaluates all active policy rules and stores:
      - policy_version: the active policy suite version
      - policy_breaches: count of breached rules
      - policy_rule_ids: semicolon-separated list of breached rule IDs
      - policy_reasons: semicolon-separated list of breached rule titles
      - policy_citations: pipe-separated list of breached rule citations
      - policy_risk_points: sum of points from all breached rules
    """
    result = df.copy()
    evaluations = result.apply(evaluate_policy, axis=1)
    result["policy_version"] = POLICY_VERSION
    result["policy_breaches"] = evaluations.apply(lambda breaches: len(breaches))
    result["policy_rule_ids"] = evaluations.apply(
        lambda breaches: "; ".join(str(breach["rule_id"]) for breach in breaches)
    )
    result["policy_reasons"] = evaluations.apply(
        lambda breaches: "; ".join(str(breach["title"]) for breach in breaches)
    )
    result["policy_citations"] = evaluations.apply(
        lambda breaches: " | ".join(str(breach["citation"]) for breach in breaches)
    )
    result["policy_risk_points"] = evaluations.apply(
        lambda breaches: sum(int(breach["points"]) for breach in breaches)
    )
    return result