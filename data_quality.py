"""Input mapping, standardisation, and data-quality checks for transaction files."""

from __future__ import annotations

from dataclasses import dataclass
import re

import pandas as pd


REQUIRED_FIELDS = (
    "Transaction_ID",
    "Employee_ID",
    "Department",
    "Date",
    "Category",
    "Amount_USD",
    "Merchant",
    "Approval_Status",
)

OPTIONAL_FIELDS = ("Description",)

ALLOWED_APPROVAL_STATUSES = frozenset({"Approved", "Pending", "Rejected"})


@dataclass
class DataQualityReport:
    errors: list[str]
    warnings: list[str]
    metrics: dict[str, int]

    @property
    def is_valid(self) -> bool:
        return not self.errors


def infer_column_mapping(columns: list[str]) -> dict[str, str | None]:
    """Match expected fields without guessing when the source is ambiguous.

    Normalises column names to lowercase for alias matching. Returns a mapping
    from AuditGuard canonical field names to the source CSV column names.
    If a field cannot be matched, the value is None, which will cause the
    caller to prompt the user for explicit mapping.
    """
    normalised = {str(column).strip().lower(): str(column) for column in columns}
    aliases: dict[str, tuple[str, ...]] = {
        "Transaction_ID": ("transaction_id", "transaction id", "id", "claim_id", "claim id"),
        "Employee_ID": ("employee_id", "employee id", "employee", "employee_number"),
        "Department": ("department", "cost_center", "cost center", "cost centre"),
        "Date": ("date", "transaction_date", "transaction date", "expense_date", "expense date"),
        "Category": ("category", "expense_category", "expense type"),
        "Amount_USD": ("amount_usd", "amount", "amount usd", "usd_amount"),
        "Merchant": ("merchant", "vendor", "supplier", "payee"),
        "Approval_Status": ("approval_status", "approval status", "approval", "status"),
        "Description": ("description", "memo", "narrative", "details"),
    }
    result: dict[str, str | None] = {}
    for field in (*REQUIRED_FIELDS, *OPTIONAL_FIELDS):
        matched: str | None = None
        for alias in aliases[field]:
            if alias in normalised:
                matched = normalised[alias]
                break
        result[field] = matched
    return result


def standardise_transactions(raw_df: pd.DataFrame, mapping: dict[str, str | None]) -> tuple[pd.DataFrame, DataQualityReport]:
    """Map a supplied file to AuditGuard's schema and return quality evidence.

    Validates that all required fields are mapped, each source column maps to
    a unique target field, and that data conforms to expected types and constraints.
    Returns a cleaned DataFrame and a DataQualityReport describing any errors
    or warnings found during standardisation.
    """
    errors: list[str] = []
    warnings: list[str] = []

    missing_mappings = [field for field in REQUIRED_FIELDS if not mapping.get(field)]
    if missing_mappings:
        errors.append(f"Map all required fields before analysis: {', '.join(missing_mappings)}.")
        return pd.DataFrame(), DataQualityReport(errors, warnings, {"source_rows": len(raw_df)})

    mapped_sources = [mapping[field] for field in REQUIRED_FIELDS]
    if len(set(mapped_sources)) != len(mapped_sources):
        errors.append("Each required field must map to a different source column.")
        return pd.DataFrame(), DataQualityReport(errors, warnings, {"source_rows": len(raw_df)})

    selected_columns = {field: mapping[field] for field in REQUIRED_FIELDS}
    if mapping.get("Description"):
        selected_columns["Description"] = mapping["Description"]

    result = raw_df[list(selected_columns.values())].rename(
        columns={source: canonical for canonical, source in selected_columns.items()}
    ).copy()

    if "Description" not in result:
        result["Description"] = ""

    # Normalise date and amount columns with strict coercion
    result["Date"] = pd.to_datetime(result["Date"], errors="coerce")
    result["Amount_USD"] = pd.to_numeric(result["Amount_USD"], errors="coerce")

    # Strip and normalise string fields
    for field in ("Transaction_ID", "Employee_ID", "Department", "Category", "Merchant", "Approval_Status", "Description"):
        result[field] = result[field].fillna("").astype(str).str.strip()

    # ── Validation checks ──────────────────────────────────────────────
    invalid_dates = int(result["Date"].isna().sum())
    invalid_amounts = int(result["Amount_USD"].isna().sum())
    negative_amounts = int((result["Amount_USD"].fillna(0) < 0).sum())
    blank_identifiers = int((result["Transaction_ID"] == "").sum())
    duplicate_ids = int(result["Transaction_ID"].duplicated(keep=False).sum())
    blank_required = int(
        sum((result[field] == "").sum() for field in ("Employee_ID", "Department", "Category", "Merchant", "Approval_Status"))
    )
    unknown_approvals = int((~result["Approval_Status"].isin(ALLOWED_APPROVAL_STATUSES)).sum())

    if invalid_dates:
        errors.append(f"{invalid_dates} row(s) have an invalid Date.")
    if invalid_amounts or negative_amounts:
        total_bad = invalid_amounts + negative_amounts
        errors.append(f"{total_bad} row(s) have a missing or negative Amount_USD.")
    if blank_identifiers:
        errors.append(f"{blank_identifiers} row(s) are missing a Transaction_ID.")
    if duplicate_ids:
        warnings.append(f"{duplicate_ids} row(s) share a Transaction_ID and should be reviewed before evidence export.")
    if blank_required:
        warnings.append(f"{blank_required} required business field(s) are blank.")
    if unknown_approvals:
        warnings.append(f"{unknown_approvals} row(s) use an unrecognised approval status.")

    # ── Metrics ────────────────────────────────────────────────────────
    valid_count = len(result) - invalid_dates - invalid_amounts - negative_amounts
    metrics = {
        "source_rows": len(raw_df),
        "valid_rows": max(valid_count, 0),
        "invalid_dates": invalid_dates,
        "invalid_amounts": invalid_amounts + negative_amounts,
        "duplicate_transaction_rows": duplicate_ids,
        "blank_required_fields": blank_required,
        "unknown_approval_statuses": unknown_approvals,
    }

    return result, DataQualityReport(errors, warnings, metrics)