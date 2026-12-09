import streamlit as st
import pandas as pd
import numpy as np
from datetime import date, datetime, timedelta
import hmac
from html import escape
import os
import re
from sklearn.ensemble import IsolationForest
import plotly.express as px
import io
from openai import OpenAI
import json
from dataclasses import dataclass
from typing import Callable, Any

# ─── Project-specific imports ───────────────────────────────────────────────
from data_quality import REQUIRED_FIELDS, infer_column_mapping, standardise_transactions
from case_repository import (
    VALID_STATUSES,
    add_evidence,
    create_case,
    get_case,
    initialize_database,
    list_audit_events,
    list_cases,
    list_evidence,
    read_evidence,
    update_case,
    verify_evidence_integrity,
)
from policy_engine import POLICY_RULES, POLICY_TEXT, POLICY_VERSION, evaluate_dataframe
from reporting import build_audit_workpaper_pdf
from risk_scoring import add_risk_scoring
from runtime_config import get_deployment_status, get_oidc_config, get_setting

# ─── Page configuration ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="AuditGuard: Continuous Audit & Compliance Engine",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CSS: Linient (clean/minimal) theme ────────────────────────────────────
# Soft light palette: cool graces with muted accent, no neon, no dark mode
st.markdown(
    """
    <style>
      /* Root variables for the linient theme */
      :root {
        --linient-bg: #F8FAFC;
        --linient-surface: #F1F5F9;
        --linient-card: #FFFFFF;
        --linient-text: #0F172A;
        --linient-text-secondary: #475569;
        --linient-accent: #1D4ED8;
        --linient-accent-hover: #1E407A;
        --linient-border: #CBD5E1;
        --linient-success: #059669;
        --linient-warning: #D97706;
        --linient-error: #EF4444;
      }

      /* Background */
      .stApp {
        background-color: var(--linient-bg);
        color: var(--linient-text);
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif;
      }

      /* Headers & Section Headings */
      h1, h2, h3, h4, h5, h6,
      [data-testid="stHeadingWithActionElements"],
      [data-testid="stHeadingWithActionElements"] * {
        color: var(--linient-text) !important;
        font-weight: 700 !important;
        opacity: 1 !important;
      }

      /* Widget labels & body text */
      [data-testid="stWidgetLabel"],
      [data-testid="stWidgetLabel"] p,
      [data-testid="stRadio"] label,
      [data-testid="stCheckbox"] label {
        color: var(--linient-text) !important;
        font-weight: 600 !important;
      }
      [data-testid="stMarkdownContainer"] p,
      [data-testid="stCaptionContainer"] p {
        color: #1E293B;
      }

      /* Sidebar */
      [data-testid="stSidebar"] {
        background-color: var(--linient-surface);
      }
      [data-testid="stSidebar"] h1,
      [data-testid="stSidebar"] h2,
      [data-testid="stSidebar"] h3 {
        color: var(--linient-text) !important;
        font-weight: 700 !important;
      }

      /* Buttons */
      .stButton button,
      .stDownloadButton button,
      .stFormSubmitButton button,
      button[data-testid^="stBaseButton"],
      button[kind="primary"],
      button[kind="secondary"] {
        background-color: #475569 !important;
        background: #475569 !important;
        color: #FFFFFF !important;
        border-radius: 6px !important;
        border: 1px solid #334155 !important;
        font-weight: 600 !important;
        transition: background-color 0.2s;
      }
      .stButton button *,
      .stDownloadButton button *,
      .stFormSubmitButton button *,
      button[data-testid^="stBaseButton"] *,
      button[kind="primary"] *,
      button[kind="secondary"] * {
        color: #FFFFFF !important;
      }
      .stButton button:hover,
      .stDownloadButton button:hover,
      .stFormSubmitButton button:hover,
      button[data-testid^="stBaseButton"]:hover,
      button[kind="primary"]:hover,
      button[kind="secondary"]:hover {
        background-color: #334155 !important;
        background: #334155 !important;
        border-color: #1E293B !important;
        color: #FFFFFF !important;
      }

      /* Text inputs and selectors */
      .stTextInput > div > div > input,
      .stSelectbox > div > div > div,
      .stSlider > div {
        border-radius: 6px;
        border: 1px solid var(--linient-border);
        background-color: var(--linient-card);
        color: var(--linient-text);
      }
      .stTextInput > div > div > input:focus,
      .stSelectbox > div > div > div:focus-within {
        border-color: var(--linient-accent);
        box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.1);
      }

      /* Metrics */
      [data-testid="stMetric"] {
        background-color: var(--linient-card);
        border: 1px solid var(--linient-border);
        border-radius: 10px;
        padding: 0.85rem 1rem;
      }
      [data-testid="stMetricLabel"],
      [data-testid="stMetricLabel"] p,
      .metric-label {
        color: var(--linient-text-secondary) !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
      }
      [data-testid="stMetricValue"],
      [data-testid="stMetricValue"] > div,
      .metric-value {
        color: var(--linient-text) !important;
        font-weight: 700 !important;
        font-size: 1.75rem !important;
        font-variant-numeric: tabular-nums;
        letter-spacing: -0.01em;
      }
      [data-testid="stMetricDelta"],
      .metric-delta {
        color: var(--linient-accent) !important;
        font-weight: 600 !important;
      }

      /* Tabs */
      [data-baseweb="tab-list"] {
        gap: 1.5rem;
        border-bottom: 1px solid var(--linient-border);
      }
      [data-baseweb="tab"] {
        color: #334155 !important;
        font-weight: 600 !important;
        padding-bottom: 0.6rem;
      }
      [data-baseweb="tab"][aria-selected="true"] {
        color: var(--linient-accent) !important;
        font-weight: 700 !important;
      }

      /* Expanders */
      [data-testid="stExpander"] summary,
      [data-testid="stExpander"] summary p,
      .streamlit-expanderHeader {
        color: var(--linient-text) !important;
        font-weight: 600 !important;
        background-color: var(--linient-surface);
        border-radius: 6px;
      }
      .streamlit-expanderContent {
        background-color: var(--linient-card);
        border: 1px solid var(--linient-border);
        border-radius: 0 0 6px 6px;
      }

      /* Dataframes */
      .stDataFrame {
        background-color: var(--linient-card);
        border-radius: 6px;
      }

      /* Main content max width */
      .main .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2.5rem;
        max-width: 1360px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ─── Helpers ────────────────────────────────────────────────────────────────
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"


def get_ai_configuration() -> tuple:
    """Read server-side drafting settings; browser users never supply or see the key."""
    api_key = get_setting("OPENAI_API_KEY")
    model = get_setting("OPENAI_MODEL", DEFAULT_OPENAI_MODEL) or DEFAULT_OPENAI_MODEL
    return (api_key or None), model


def redact_for_ai(record: dict) -> dict:
    """Minimise personal data before sending a transaction to an external AI service."""
    allowed_fields = (
        "Transaction_ID",
        "Department",
        "Date",
        "Category",
        "Amount_USD",
        "Merchant",
        "Approval_Status",
        "Description",
        "policy_version",
        "policy_rule_ids",
        "policy_reasons",
        "policy_citations",
        "risk_level",
        "risk_score",
        "risk_drivers",
    )
    redacted = {field: record.get(field) for field in allowed_fields if field in record}
    description = str(redacted.get("Description", ""))
    description = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[redacted email]", description)
    description = re.sub(r"\+?\d[\d\s().-]{7,}\d", "[redacted phone]", description)
    redacted["Description"] = description
    return redacted


def generate_synthetic_data(n=200, seed=42):
    np.random.seed(seed)
    start_date = datetime.now() - timedelta(days=365)
    departments = ["Sales", "Technology", "Operations", "Finance", "Risk"]
    categories = ["Travel", "Client Entertainment", "Hardware", "Software Subscription", "Meal"]
    merchants = ["Delta Airlines", "Hilton", "Starbucks", "Amazon", "Local Taxi", "VendorX", "Acme Tech"]

    rows = []
    for i in range(n):
        tx_date = start_date + timedelta(days=int(np.random.rand() * 365))
        category = np.random.choice(categories, p=[0.25, 0.15, 0.08, 0.12, 0.4])
        amount = 0.0
        if category == "Travel":
            amount = np.round(np.random.normal(350, 150), 2)
        elif category == "Client Entertainment":
            amount = np.round(np.random.normal(180, 80), 2)
        elif category == "Hardware":
            amount = np.round(np.random.normal(1200, 800), 2)
        elif category == "Software Subscription":
            amount = np.round(np.random.normal(150, 60), 2)
        else:
            amount = np.round(np.random.normal(30, 25), 2)

        amount = float(abs(amount))

        merchant = np.random.choice(merchants)
        approval = np.random.choice(["Approved", "Pending", "Rejected"], p=[0.85, 0.1, 0.05])

        rows.append({
            "Transaction_ID": f"TX{100000 + i}",
            "Employee_ID": f"E{1000 + np.random.randint(0,200)}",
            "Department": np.random.choice(departments),
            "Date": tx_date.date(),
            "Category": category,
            "Amount_USD": round(amount, 2),
            "Merchant": merchant,
            "Approval_Status": approval,
            "Description": f"Auto-generated {category} expense"
        })

    df = pd.DataFrame(rows)

    # Plant anomalies
    for idx in np.random.choice(df.index, 2, replace=False):
        df.at[idx, "Amount_USD"] = float(np.random.randint(5001, 15000))
        df.at[idx, "Description"] += " -- LARGE AMOUNT"

    weekend_candidates = df[df["Date"].apply(lambda d: d.weekday() >= 5)]
    if not weekend_candidates.empty:
        weekend_idxs = weekend_candidates.sample(min(2, len(weekend_candidates)), replace=False).index
        for idx in weekend_idxs:
            df.at[idx, "Description"] += " -- WEEKEND CLAIM"

    vendor_idxs = df[df["Merchant"] == "VendorX"].sample(min(3, df[df["Merchant"] == "VendorX"].shape[0])).index
    for idx in vendor_idxs:
        df.at[idx, "Approval_Status"] = "Pending"
        df.at[idx, "Description"] += " -- UNAPPROVED VENDOR"

    rep_emp = df.iloc[0]["Employee_ID"]
    micro_idxs = df[df["Employee_ID"] == rep_emp].sample(min(3, df[df["Employee_ID"] == rep_emp].shape[0])).index
    for idx in micro_idxs:
        df.at[idx, "Amount_USD"] = 2.5
        df.at[idx, "Description"] += " -- MICRO TRANSACTION"

    meal_candidates = df[df["Category"] == "Meal"]
    if not meal_candidates.empty:
        meal_idx = meal_candidates.sample(1).index
        df.at[meal_idx[0], "Amount_USD"] = 250.0
        df.at[meal_idx[0], "Description"] += " -- MEAL OVER CAP"

    return df


def compute_anomalies(df, contamination=0.05):
    clf = IsolationForest(contamination=float(contamination), random_state=42)
    X = df[["Amount_USD"]].fillna(0)
    clf.fit(X)
    scores = clf.decision_function(X)
    is_anom = clf.predict(X) == -1
    df = df.copy()
    df["anomaly_score"] = -scores
    df["is_isolation_anomaly"] = is_anom

    df = evaluate_dataframe(df)
    # Monitoring controls are separate from policy breaches. This distinction is
    # essential when an auditor explains why a transaction entered the queue.
    df["flag_amount_over_limit"] = df["Amount_USD"] > 2500
    df["flag_weekend"] = df["Date"].apply(lambda d: pd.to_datetime(d).weekday() >= 5)
    df["flag_approval_missing"] = df["Approval_Status"].isin(["Pending", "Rejected"])

    df["is_policy_breach"] = df["policy_breaches"] > 0
    return add_risk_scoring(df)


def analyze_with_llm(record: dict, policy_text: str, api_key: str | None = None, model: str = DEFAULT_OPENAI_MODEL) -> str:
    system_prompt = (
        "You are an internal audit assistant tasked with evaluating a single expense transaction against the Corporate Travel & Expense Policy. "
        "Produce a concise structured finding using the 5 C's Audit Framework: Criteria, Condition, Cause, Consequence, Corrective Action. "
        "Output in clear markdown with headings for each of the 5 C's. Keep the analysis factual and cite the policy rule exactly."
    )

    minimised_record = redact_for_ai(record)
    user_prompt = f"Policy:\n{policy_text}\n\nTransaction Data:\n{json.dumps(minimised_record, default=str, indent=2)}\n\nPlease analyze and produce the 5 C's." 

    if api_key:
        try:
            client = OpenAI(api_key=api_key)
            response = client.responses.create(
                model=model,
                instructions=system_prompt,
                input=user_prompt,
                max_output_tokens=600,
                store=False,
            )
            return response.output_text or "[AI generation returned no text. Use mock mode or retry.]"
        except Exception:
            return "[AI generation is unavailable. No finding was generated; use mock mode or retry.]"
    else:
        criteria = "Meal cap: $50 per meal." if record.get("Category") == "Meal" and record.get("Amount_USD", 0) > 50 else "Expense policy limit or approval requirement breached."
        condition = f"Transaction {record.get('Transaction_ID')} charged ${record.get('Amount_USD')} for {record.get('Category')} at {record.get('Merchant')} (Approval: {record.get('Approval_Status')})."
        cause = "Lack of manager approval or vendor pre-approval; possible user misunderstanding of policy."
        consequence = f"Potential unauthorized spending of ${record.get('Amount_USD')}, reputational and regulatory risk if repetitive or large." 
        corrective = "Require manager to repay/approve; enforce pre-approval for hardware and train staff on caps. Implement automated blocking rules."
        md = (
            f"## Criteria\n{criteria}\n\n"
            f"## Condition\n{condition}\n\n"
            f"## Cause\n{cause}\n\n"
            f"## Consequence\n{consequence}\n\n"
            f"## Corrective Action\n{corrective}\n"
        )
        return md


def to_markdown_findings(findings):
    md_parts = ["# AuditGuard Audit Workpaper\n"]
    for f in findings:
        md_parts.append(f"## Transaction {f['Transaction_ID']}\n")
        md_parts.append(f["finding_text"] + "\n---\n")
    return "\n".join(md_parts)


MAX_CSV_BYTES = 25 * 1024 * 1024


def _sanitize_csv_cell(value: Any) -> Any:
    """Neutralise spreadsheet formula injection on exported string cells."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def df_to_csv_bytes(df):
    safe_df = df.copy()
    for col in safe_df.select_dtypes(include=["object", "string"]).columns:
        safe_df[col] = safe_df[col].map(_sanitize_csv_cell)
    buf = io.StringIO()
    safe_df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def risk_summary(df):
    flagged = df[df["is_flagged"]]
    summary = {
        "total": int(len(df)),
        "flagged": int(flagged.shape[0]),
        "amount_at_risk": float(flagged["Amount_USD"].sum()),
        "weekend_claims": int(flagged["flag_weekend"].sum()),
        "pending_or_rejected": int(flagged["flag_approval_missing"].sum()),
        "large_amounts": int(flagged["flag_amount_over_limit"].sum()),
        "policy_breaches": int(flagged["is_policy_breach"].sum()),
        "critical": int((df["risk_level"] == "Critical").sum()),
    }
    return summary


def _resolve_authenticated_user() -> tuple[str | None, bool]:
    """Enforce OIDC or APP_ACCESS_KEY authentication when configured."""
    oidc = get_oidc_config()
    if oidc["configured"]:
        if oidc["streamlit_native"] and hasattr(st, "user") and hasattr(st, "login"):
            if not getattr(st.user, "is_logged_in", False):
                st.warning("Authentication is required to access AuditGuard.")
                if st.button("Sign in with OIDC", type="primary"):
                    st.login()
                return None, True
            identity = getattr(st.user, "email", None) or getattr(st.user, "name", None) or "Authenticated Auditor"
            return str(identity), False

        # Support OIDC reverse-proxy identity headers (e.g. oauth2-proxy / ALB OIDC)
        try:
            headers = st.context.headers
            for header in ("X-Auth-Request-Email", "X-Forwarded-User", "X-Forwarded-Email"):
                val = headers.get(header)
                if val:
                    return str(val).strip(), False
        except Exception:
            pass

    access_key = get_setting("APP_ACCESS_KEY")
    if access_key:
        if st.session_state.get("authenticated_user"):
            return str(st.session_state["authenticated_user"]), False
        attempts = int(st.session_state.get("auth_failed_attempts", 0))
        if attempts >= 5:
            st.error("Too many failed sign-in attempts. Restart your session to try again.")
            return None, True
        with st.form("app_passcode_login"):
            st.subheader("Sign in")
            operator = st.text_input("Auditor name or email", value="")
            passcode = st.text_input("Access passcode", type="password")
            submitted = st.form_submit_button("Sign in", type="primary")
        if submitted:
            if hmac.compare_digest(passcode.encode("utf-8"), access_key.encode("utf-8")):
                st.session_state["auth_failed_attempts"] = 0
                st.session_state["authenticated_user"] = operator.strip() or "Authenticated Auditor"
                st.rerun()
            else:
                st.session_state["auth_failed_attempts"] = attempts + 1
                st.error("Invalid access passcode.")
        return None, True

    return None, False


# ─── Main application ───────────────────────────────────────────────────────
def main():
    deploy_status = get_deployment_status()
    initialize_database()
    
    # Clean enterprise masthead
    st.markdown(
        f"""
        <div style="
          padding: 0.25rem 0 1rem 0;
          margin-bottom: 1.25rem;
          border-bottom: 1px solid var(--linient-border);
        ">
          <div style="
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--linient-accent);
            margin-bottom: 0.25rem;
          ">Internal Audit Workbench · Policy {escape(POLICY_VERSION)}</div>
          <h1 style="color: var(--linient-text); margin: 0; font-size: 1.85rem; line-height: 1.2;">AuditGuard</h1>
          <p style="color: var(--linient-text-secondary); margin: 0.3rem 0 0 0; font-size: 0.95rem;">
            Continuous Transaction Audit &amp; Compliance Review
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    authenticated_user, should_stop = _resolve_authenticated_user()
    if should_stop:
        return

    # Prominent Data Source & CSV Upload bar on main page (visible even if sidebar is collapsed)
    data_source = st.radio(
        "Data Source",
        ["Synthetic Demo Data", "Upload Transaction CSV"],
        index=0,
        horizontal=True,
    )
    use_demo = data_source == "Synthetic Demo Data"
    uploaded = None
    raw_uploaded_df = None
    column_mapping = None
    if not use_demo:
        uploaded = st.file_uploader("Upload transaction CSV (max 25 MB)", type=["csv"])
        if uploaded is not None:
            try:
                if uploaded.size > MAX_CSV_BYTES:
                    st.error("CSV file exceeds the 25 MB size limit.")
                else:
                    raw_uploaded_df = pd.read_csv(uploaded)
                    inferred_mapping = infer_column_mapping(raw_uploaded_df.columns.tolist())
                    with st.expander("Map source columns", expanded=True):
                        st.caption("Confirm the source field for each required AuditGuard field.")
                        column_mapping = {}
                        choices = [""] + raw_uploaded_df.columns.tolist()
                        for field in (*REQUIRED_FIELDS, "Description"):
                            inferred = inferred_mapping[field]
                            default_index = choices.index(inferred) if inferred in choices else 0
                            column_mapping[field] = st.selectbox(
                                field.replace("_", " "),
                                choices,
                                index=default_index,
                                key=f"mapping_{field}",
                            ) or None
            except Exception:
                st.error("The CSV could not be read. Confirm it is UTF-8 CSV data.")
                raw_uploaded_df = None

    with st.sidebar:
        st.header("Settings")
        if deploy_status["is_production_ready"]:
            st.caption("Mode: Production (PostgreSQL · Amazon S3 · OIDC)")
        else:
            st.caption(f"Backend: {deploy_status['database']} · {deploy_status['storage']} · {deploy_status['auth']}")

        contamination = st.slider(
            "Contamination / Anomaly Sensitivity",
            min_value=0.01,
            max_value=0.2,
            value=0.05,
            step=0.01,
        )
        api_key, ai_model = get_ai_configuration()
        if api_key:
            use_standard_templates = st.checkbox("Use standard finding templates", value=False)
        else:
            use_standard_templates = True
        st.markdown("---")
        if authenticated_user:
            reviewer_name = authenticated_user
            st.text_input("Reviewer / operator", value=reviewer_name, disabled=True)
            if hasattr(st, "logout") and get_oidc_config()["streamlit_native"]:
                if st.button("Sign out"):
                    st.logout()
            elif st.session_state.get("authenticated_user"):
                if st.button("Sign out"):
                    st.session_state.pop("authenticated_user", None)
                    st.rerun()
        else:
            reviewer_name = st.text_input("Reviewer / operator", value="Demo Auditor")

    if use_demo:
        raw_demo_df = generate_synthetic_data(200)
        demo_mapping = {field: field for field in (*REQUIRED_FIELDS, "Description")}
        df, quality_report = standardise_transactions(raw_demo_df, demo_mapping)
    else:
        if uploaded is None or raw_uploaded_df is None:
            st.info("Please upload a CSV or toggle on 'Use Synthetic Demo Data'.")
            return
        else:
            df, quality_report = standardise_transactions(raw_uploaded_df, column_mapping or {})
            if not quality_report.is_valid:
                st.error("Analysis is blocked until the input errors below are corrected.")

    with st.expander("Data quality report", expanded=not use_demo):
        metrics = quality_report.metrics
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("Source Rows", metrics.get("source_rows", 0))
        q2.metric("Valid Rows", metrics.get("valid_rows", 0))
        q3.metric("Invalid Dates / Amounts", metrics.get("invalid_dates", 0) + metrics.get("invalid_amounts", 0))
        q4.metric("Duplicate Transaction Rows", metrics.get("duplicate_transaction_rows", 0))
        for error in quality_report.errors:
            st.error(error)
        for warning in quality_report.warnings:
            st.warning(warning)

    if not quality_report.is_valid:
        return

    df = compute_anomalies(df, contamination=contamination)
    summary = risk_summary(df)

    try:
        csv_bytes = df_to_csv_bytes(df)
        st.sidebar.download_button("Download Sample CSV", csv_bytes, file_name="sample_transactions.csv", mime="text/csv")
    except Exception:
        pass

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Transactions", summary["total"])
    col2.metric("Flagged Transactions", summary["flagged"])
    col3.metric("Isolation Anomalies", int(df["is_isolation_anomaly"].sum()))
    col4.metric("Amount at Risk", f"${summary['amount_at_risk']:,.2f}")

    st.subheader("Audit Summary")
    a, b, c, d = st.columns(4)
    a.metric("Weekend Claims", summary["weekend_claims"])
    b.metric("Pending / Rejected", summary["pending_or_rejected"])
    c.metric("Large Transactions", summary["large_amounts"])
    d.metric("Critical Risk", summary["critical"])

    tabs = st.tabs(["Transactions", "Anomaly Analysis", "Audit Findings & Export", "Cases & Evidence"])

    with tabs[0]:
        st.subheader("Prioritised Review Queue")
        f1, f2, f3 = st.columns([2, 2, 1])
        selected_levels = f1.multiselect("Risk level", ["Critical", "High", "Moderate", "Low"], default=["Critical", "High", "Moderate", "Low"])
        selected_departments = f2.multiselect("Department", sorted(df["Department"].unique()), default=sorted(df["Department"].unique()))
        flagged_only = f3.checkbox("Flagged only", value=True)
        display_df = df[df["risk_level"].isin(selected_levels) & df["Department"].isin(selected_departments)]
        if flagged_only:
            display_df = display_df[display_df["is_flagged"]]
        st.caption(f"Policy version: {POLICY_VERSION}. Monitoring alerts and policy breaches are labelled separately.")
        st.dataframe(
            display_df.sort_values(by=["risk_score", "Date"], ascending=[False, False]).reset_index(drop=True),
            use_container_width=True,
            column_config={
                "risk_score": st.column_config.ProgressColumn("Risk score", min_value=0, max_value=100),
                "policy_breaches": st.column_config.NumberColumn("Policy breaches"),
            },
        )

    with tabs[1]:
        st.subheader("Risk & Anomaly Overview")
        c_left, c_right = st.columns(2)

        with c_left:
            risk_counts = (
                df["risk_level"]
                .value_counts()
                .reindex(["Critical", "High", "Moderate", "Low"], fill_value=0)
                .reset_index()
            )
            risk_counts.columns = ["Risk Level", "Transactions"]
            fig_levels = px.bar(
                risk_counts,
                x="Risk Level",
                y="Transactions",
                color="Risk Level",
                text="Transactions",
                color_discrete_map={"Critical": "#DC2626", "High": "#EA580C", "Moderate": "#D97706", "Low": "#64748B"},
                template="plotly_white",
                title="Transactions by Risk Level",
            )
            fig_levels.update_traces(textposition="outside", showlegend=False)
            fig_levels.update_layout(
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                font=dict(color="#0F172A", size=13),
                title_font=dict(color="#0F172A", size=15),
                xaxis=dict(title="", linecolor="#CBD5E1"),
                yaxis=dict(title="Number of Transactions", gridcolor="#E2E8F0", linecolor="#CBD5E1"),
                margin=dict(l=20, r=20, t=50, b=20),
            )
            st.plotly_chart(fig_levels, use_container_width=True)

        with c_right:
            flagged_df = df[df["is_flagged"]]
            cat_summary = (
                flagged_df.groupby("Category", as_index=False)["Amount_USD"]
                .sum()
                .sort_values("Amount_USD", ascending=True)
            )
            if cat_summary.empty:
                st.info("No flagged transactions to chart by category.")
            else:
                fig_cat = px.bar(
                    cat_summary,
                    x="Amount_USD",
                    y="Category",
                    orientation="h",
                    text=cat_summary["Amount_USD"].map(lambda v: f"${v:,.0f}"),
                    template="plotly_white",
                    title="Flagged Spending by Category ($)",
                )
                fig_cat.update_traces(marker_color="#475569", textposition="outside")
                fig_cat.update_layout(
                    paper_bgcolor="#FFFFFF",
                    plot_bgcolor="#FFFFFF",
                    font=dict(color="#0F172A", size=13),
                    title_font=dict(color="#0F172A", size=15),
                    xaxis=dict(title="Flagged Amount (USD)", tickprefix="$", gridcolor="#E2E8F0", linecolor="#CBD5E1"),
                    yaxis=dict(title="", linecolor="#CBD5E1"),
                    margin=dict(l=20, r=40, t=50, b=20),
                )
                st.plotly_chart(fig_cat, use_container_width=True)

        with st.expander("Detailed Transaction Timeline (Date vs Amount)"):
            use_log_y = st.checkbox("Use log scale for Amount ($)", value=False)
            chart_df = df.sort_values("Date").copy()
            chart_df["marker_size"] = chart_df["risk_score"].clip(lower=12)
            fig = px.scatter(
                chart_df,
                x="Date",
                y="Amount_USD",
                color="risk_level",
                size="marker_size",
                size_max=18,
                log_y=use_log_y,
                category_orders={"risk_level": ["Critical", "High", "Moderate", "Low"]},
                hover_data=["Transaction_ID", "Employee_ID", "Category", "Date", "Approval_Status", "Merchant", "risk_score", "risk_drivers", "Description"],
                color_discrete_map={"Critical": "#DC2626", "High": "#EA580C", "Moderate": "#D97706", "Low": "#64748B"},
                template="plotly_white",
                title="Transactions by Date, Amount, and Risk Level",
            )
            fig.update_layout(
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                font=dict(color="#0F172A", size=13),
                title_font=dict(color="#0F172A", size=15),
                legend_title_text="Risk Level",
                xaxis=dict(title="Transaction Date", gridcolor="#E2E8F0", linecolor="#CBD5E1"),
                yaxis=dict(title="Amount (USD)", tickprefix="$", gridcolor="#E2E8F0", linecolor="#CBD5E1"),
                margin=dict(l=20, r=20, t=50, b=20),
            )
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Rule Flags Breakdown")
        st.dataframe(
            df[["Transaction_ID", "risk_level", "risk_score", "risk_drivers", "Employee_ID", "Date", "Category", "Amount_USD", "Merchant", "Approval_Status", "policy_rule_ids", "flag_amount_over_limit", "flag_weekend", "flag_approval_missing", "is_isolation_anomaly", "flag_employee_amount_deviation", "flag_possible_duplicate", "flag_possible_split", "flag_rare_merchant"]][df["is_flagged"]].sort_values("risk_score", ascending=False),
            use_container_width=True,
        )

    with tabs[2]:
        st.subheader("Generate Findings & Export")
        flagged = df[df["is_flagged"]].copy()
        if flagged.empty:
            st.info("No flagged transactions to generate findings for.")
        else:
            st.markdown("Select a flagged Transaction to generate a 5 C's finding:")
            txn_list = flagged["Transaction_ID"].tolist()
            selected_tx = st.selectbox("Flagged Transaction", txn_list)
            if "findings" not in st.session_state:
                st.session_state.findings = []

            selected_row = flagged[flagged["Transaction_ID"] == selected_tx].iloc[0].to_dict()
            s1, s2, s3, s4 = st.columns(4)
            s1.metric("Amount", f"${float(selected_row.get('Amount_USD', 0)):,.2f}")
            s2.metric("Risk Score", f"{int(selected_row.get('risk_score', 0))}/100 ({selected_row.get('risk_level', 'Low')})")
            s3.metric("Category", str(selected_row.get("Category", "")))
            s4.metric("Approval", str(selected_row.get("Approval_Status", "")))
            st.markdown(
                f"**Employee:** {escape(str(selected_row.get('Employee_ID', '')))} · "
                f"**Department:** {escape(str(selected_row.get('Department', '')))} · "
                f"**Date:** {escape(str(selected_row.get('Date', '')))} · "
                f"**Merchant:** {escape(str(selected_row.get('Merchant', '')))}"
            )
            if selected_row.get("policy_rule_ids"):
                st.markdown(f"**Policy Breaches:** `{selected_row.get('policy_rule_ids')}` — {escape(str(selected_row.get('policy_reasons', '')))}")
            if selected_row.get("risk_drivers"):
                st.markdown(f"**Risk Drivers:** {escape(str(selected_row.get('risk_drivers', '')))}")
            if selected_row.get("Description"):
                st.caption(f"Description: {selected_row.get('Description')}")

            if st.button("Generate Audit Finding"):
                with st.spinner("Drafting audit finding..."):
                    use_key = api_key if (api_key and not use_standard_templates) else None
                    finding_text = analyze_with_llm(selected_row, POLICY_TEXT, use_key, ai_model)
                    existing = st.session_state.findings
                    if not any(f.get("Transaction_ID") == selected_tx for f in existing):
                        existing.append({"Transaction_ID": selected_tx, "finding_text": finding_text})
                    else:
                        for item in existing:
                            if item["Transaction_ID"] == selected_tx:
                                item["finding_text"] = finding_text
                                break
                    st.session_state.findings = existing
                    st.success("Finding generated and saved in session.")

            if st.button("Generate Findings for All Flagged"):
                with st.spinner("Drafting findings for flagged transactions..."):
                    use_key = api_key if (api_key and not use_standard_templates) else None
                    added = 0
                    existing = st.session_state.findings
                    for _, r in flagged.iterrows():
                        txid = r["Transaction_ID"]
                        if any(f.get("Transaction_ID") == txid for f in existing):
                            continue
                        finding_text = analyze_with_llm(r.to_dict(), POLICY_TEXT, use_key, ai_model)
                        existing.append({"Transaction_ID": txid, "finding_text": finding_text})
                        added += 1
                    st.session_state.findings = existing
                    st.success(f"Added {added} findings to session.")

            if st.button("Reset Findings"):
                st.session_state.findings = []
                st.info("Session findings reset.")

            if st.session_state.get("findings"):
                st.markdown("### Generated Findings")
                for f in st.session_state.findings:
                    st.markdown(f"**Transaction {f['Transaction_ID']}**")
                    st.markdown(f["finding_text"])

            if st.session_state.get("findings"):
                findings = st.session_state.findings
                md = to_markdown_findings(findings)
                csv_df = pd.DataFrame(findings)

                st.download_button("Export Audit Workpaper (Markdown)", md, file_name="auditguard_workpaper.md", mime="text/markdown")
                st.download_button("Export Findings (CSV)", df_to_csv_bytes(csv_df), file_name="auditguard_findings.csv", mime="text/csv")
                pdf_workpaper = build_audit_workpaper_pdf(findings, POLICY_VERSION)
                st.download_button("Export Audit Workpaper (PDF)", pdf_workpaper, file_name="auditguard_workpaper.pdf", mime="application/pdf")

    with tabs[3]:
        st.subheader("Persistent Cases & Evidence")
        st.caption("Cases retain an immutable transaction snapshot, policy version, custody history, and evidence integrity hash.")
        flagged = df[df["is_flagged"]].copy()
        if not flagged.empty:
            new_case_tx = st.selectbox("Create a case from review queue", flagged["Transaction_ID"].tolist(), key="case_source_tx")
            if st.button("Create / Open Case", type="primary"):
                source_record = flagged[flagged["Transaction_ID"] == new_case_tx].iloc[0].to_dict()
                case = create_case(source_record, reviewer_name)
                st.session_state["selected_case_id"] = case["case_id"]
                st.success(f"Case {case['case_id']} is available for review.")
        else:
            st.info("No flagged transactions are currently available to create a case.")

        cases = list_cases()
        if not cases:
            st.info("Create a case from the review queue to begin an auditable workflow.")
        else:
            cases_df = pd.DataFrame(cases)
            c1, c2, c3 = st.columns(3)
            c1.metric("Open Cases", int(cases_df["status"].isin(["Open", "In Review"]).sum()))
            c2.metric("Overdue Cases", int((pd.to_datetime(cases_df["due_date"]).dt.date < date.today()).sum()))
            c3.metric("Critical / High", int(cases_df["risk_level"].isin(["Critical", "High"]).sum()))
            st.dataframe(
                cases_df[["case_id", "transaction_id", "risk_level", "risk_score", "status", "assigned_to", "due_date", "policy_rule_ids", "updated_at"]],
                use_container_width=True,
            )

            case_ids = cases_df["case_id"].tolist()
            saved_case_id = st.session_state.get("selected_case_id")
            initial_index = case_ids.index(saved_case_id) if saved_case_id in case_ids else 0
            selected_case_id = st.selectbox(
                "Case to review",
                case_ids,
                index=initial_index,
                format_func=lambda value: f"{value} — {cases_df.loc[cases_df['case_id'] == value, 'transaction_id'].iloc[0]}",
            )
            selected_case = get_case(selected_case_id)

            left, right = st.columns([3, 2])
            with left:
                with st.form(f"case_update_{selected_case_id}"):
                    status = st.selectbox("Case status", VALID_STATUSES, index=VALID_STATUSES.index(selected_case["status"]))
                    assigned_to = st.text_input("Case owner", value=selected_case["assigned_to"])
                    due_date = st.date_input("Target completion date", value=date.fromisoformat(selected_case["due_date"]))
                    disposition = st.text_area("Disposition / review conclusion", value=selected_case["disposition"])
                    remediation_action = st.text_area("Remediation action", value=selected_case["remediation_action"])
                    save_case = st.form_submit_button("Save case update")
                if save_case:
                    update_case(
                        selected_case_id,
                        status=status,
                        assigned_to=assigned_to,
                        due_date=due_date,
                        disposition=disposition,
                        remediation_action=remediation_action,
                        actor=reviewer_name,
                    )
                    st.success("Case update recorded in the audit trail.")

            with right:
                st.markdown("#### Evidence custody")
                evidence_upload = st.file_uploader(
                    "Attach evidence (10 MB maximum)",
                    type=["pdf", "png", "jpg", "jpeg", "csv", "xlsx", "docx", "txt"],
                    key=f"evidence_upload_{selected_case_id}",
                )
                if st.button("Attach evidence", key=f"attach_{selected_case_id}"):
                    if evidence_upload is None:
                        st.warning("Select an evidence file first.")
                    else:
                        try:
                            add_evidence(
                                selected_case_id,
                                filename=evidence_upload.name,
                                content=evidence_upload.getvalue(),
                                mime_type=evidence_upload.type or "application/octet-stream",
                                actor=reviewer_name,
                            )
                            st.success("Evidence attached with a SHA-256 integrity hash.")
                        except ValueError as error:
                            st.error(str(error))

                evidence_items = list_evidence(selected_case_id)
                if evidence_items:
                    for evidence in evidence_items:
                        integrity = verify_evidence_integrity(evidence)
                        integrity_label = "Integrity verified" if integrity else ("Integrity check failed" if integrity is False else "File missing")
                        st.caption(f"{evidence['original_filename']} · {evidence['byte_size']:,} bytes · {integrity_label} · SHA-256 {evidence['sha256'][:16]}…")
                        content = read_evidence(evidence)
                        if content is not None:
                            st.download_button(
                                f"Download {evidence['original_filename']}",
                                content,
                                file_name=evidence["original_filename"],
                                mime=evidence["mime_type"],
                                key=f"download_{evidence['evidence_id']}",
                            )
                        else:
                            st.error(f"Evidence file missing from storage: {evidence['original_filename']}")
                else:
                    st.info("No evidence attached yet.")

            st.markdown("#### Audit history")
            st.dataframe(pd.DataFrame(list_audit_events(selected_case_id)), use_container_width=True)
            with st.expander("Immutable transaction snapshot"):
                st.json(json.loads(selected_case["transaction_snapshot"]))

    st.sidebar.markdown("---")
    st.sidebar.header("Policy (reference)")
    st.sidebar.text(POLICY_TEXT)
    st.sidebar.caption(f"Active ruleset: {POLICY_VERSION}")
    with st.sidebar.expander("Active policy controls"):
        for rule in POLICY_RULES:
            st.markdown(f"**{rule.rule_id} — {rule.title}**  \n{rule.citation}")


if __name__ == "__main__":
    main()