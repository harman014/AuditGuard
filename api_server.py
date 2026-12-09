"""REST backend data server for AuditGuard using FastAPI.

Exposes transaction analysis, policy rules, case management, and evidence custody
over HTTP+JSON backed by the same SQLite/PostgreSQL and local/S3 repository.
Run with:
    python -m uvicorn api_server:app --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

from collections import defaultdict, deque
import hmac
import time
from typing import Any

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from web_ui import INDEX_HTML

from case_repository import (
    add_evidence,
    create_case,
    get_case,
    initialize_database,
    list_audit_events,
    list_cases,
    list_evidence,
    update_case,
    verify_evidence_integrity,
)
from data_quality import REQUIRED_FIELDS, infer_column_mapping, standardise_transactions
from policy_engine import POLICY_RULES, POLICY_VERSION, evaluate_dataframe
from risk_scoring import add_risk_scoring
from runtime_config import get_deployment_status, get_setting

_is_prod = get_setting("ENVIRONMENT").lower() == "production"
app = FastAPI(
    title="AuditGuard Data Server",
    description="Backend API for transaction compliance analysis, case management, and evidence custody.",
    version="1.0.0",
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)

_allowed_origins = [
    origin.strip()
    for origin in get_setting("CORS_ALLOWED_ORIGINS", "http://localhost:8550,http://127.0.0.1:8550").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type", "X-API-Key"],
)

RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = int(get_setting("RATE_LIMIT_PER_MINUTE", "120") or "120")
_rate_limit_buckets: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _rate_limit_buckets[client_ip]
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX_REQUESTS:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded. Try again shortly."},
            headers={"Retry-After": str(RATE_LIMIT_WINDOW_SECONDS)},
        )
    bucket.append(now)

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"
    if request.url.path == "/":
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'"
        )
    elif request.url.path in ("/docs", "/redoc"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https://fastapi.tiangolo.com; frame-ancestors 'none'"
        )
    else:
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return response


def _require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """Enforce X-API-Key authentication; fail closed in production if unconfigured."""
    expected = get_setting("APP_ACCESS_KEY")
    if not expected:
        if get_setting("ENVIRONMENT").lower() == "production":
            raise HTTPException(status_code=503, detail="API authentication is not configured.")
        return
    if not x_api_key or not hmac.compare_digest(x_api_key.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header.")


class AnalyzeRequest(BaseModel):
    transactions: list[dict[str, Any]] = Field(..., min_length=1, max_length=5000)
    contamination: float = Field(default=0.05, ge=0.01, le=0.2)


class CreateCaseRequest(BaseModel):
    transaction: dict[str, Any]
    actor: str = Field(default="API Operator", min_length=1, max_length=120)


class UpdateCaseRequest(BaseModel):
    status: str
    assigned_to: str = ""
    due_date: str
    disposition: str = ""
    remediation_action: str = ""
    actor: str = Field(default="API Operator", min_length=1, max_length=120)


@app.on_event("startup")
def on_startup() -> None:
    initialize_database()


@app.get("/", response_class=HTMLResponse)
def root() -> HTMLResponse:
    return HTMLResponse(content=INDEX_HTML)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "deployment": get_deployment_status()}


@app.get("/api/v1/policy", dependencies=[Depends(_require_api_key)])
def get_policy() -> dict[str, Any]:
    return {
        "policy_version": POLICY_VERSION,
        "rules": [
            {
                "rule_id": r.rule_id,
                "title": r.title,
                "citation": r.citation,
                "severity": r.severity,
                "points": r.points,
            }
            for r in POLICY_RULES
        ],
    }


@app.post("/api/v1/analyze", dependencies=[Depends(_require_api_key)])
def analyze_transactions(payload: AnalyzeRequest) -> dict[str, Any]:
    raw_df = pd.DataFrame(payload.transactions)
    inferred = infer_column_mapping(raw_df.columns.tolist())
    mapping = {field: inferred.get(field) for field in (*REQUIRED_FIELDS, "Description")}
    df, quality_report = standardise_transactions(raw_df, mapping)
    if not quality_report.is_valid:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Transaction data failed quality checks.",
                "errors": quality_report.errors,
                "warnings": quality_report.warnings,
            },
        )

    amounts = df["Amount_USD"].fillna(0).astype(float)
    median = float(amounts.median())
    mad = float(np.median(np.abs(amounts - median))) or float(amounts.std(ddof=0)) or 1.0
    robust_z = np.abs(amounts - median) / (1.4826 * mad if mad else 1.0)
    threshold = float(np.quantile(robust_z, max(0.0, 1.0 - float(payload.contamination)))) if len(amounts) > 1 else float("inf")

    scored = df.copy()
    scored["anomaly_score"] = robust_z
    scored["is_isolation_anomaly"] = (robust_z >= threshold) & (robust_z > 2.5) if len(amounts) > 1 else False
    scored = evaluate_dataframe(scored)
    scored["flag_amount_over_limit"] = scored["Amount_USD"] > 2500
    scored["flag_weekend"] = scored["Date"].apply(lambda d: pd.to_datetime(d).weekday() >= 5)
    scored["flag_approval_missing"] = scored["Approval_Status"].isin(["Pending", "Rejected"])
    scored["is_policy_breach"] = scored["policy_breaches"] > 0
    scored = add_risk_scoring(scored)

    flagged = scored[scored["is_flagged"]]
    records = scored.assign(Date=scored["Date"].astype(str)).to_dict(orient="records")
    return {
        "policy_version": POLICY_VERSION,
        "summary": {
            "total": int(len(scored)),
            "flagged": int(len(flagged)),
            "amount_at_risk": float(flagged["Amount_USD"].sum()),
            "policy_breaches": int(flagged["is_policy_breach"].sum()),
            "critical": int((scored["risk_level"] == "Critical").sum()),
        },
        "quality_warnings": quality_report.warnings,
        "transactions": records,
    }


@app.get("/api/v1/cases", dependencies=[Depends(_require_api_key)])
def api_list_cases() -> dict[str, Any]:
    cases = list_cases()
    return {"count": len(cases), "cases": cases}


@app.post("/api/v1/cases", status_code=201, dependencies=[Depends(_require_api_key)])
def api_create_case(payload: CreateCaseRequest) -> dict[str, Any]:
    if "Transaction_ID" not in payload.transaction:
        raise HTTPException(status_code=422, detail="transaction.Transaction_ID is required.")
    return create_case(payload.transaction, payload.actor)


@app.get("/api/v1/cases/{case_id}", dependencies=[Depends(_require_api_key)])
def api_get_case(case_id: str) -> dict[str, Any]:
    case = get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found.")
    return {
        "case": case,
        "evidence": list_evidence(case_id),
        "audit_events": list_audit_events(case_id),
    }


@app.patch("/api/v1/cases/{case_id}", dependencies=[Depends(_require_api_key)])
def api_update_case(case_id: str, payload: UpdateCaseRequest) -> dict[str, Any]:
    try:
        return update_case(
            case_id,
            status=payload.status,
            assigned_to=payload.assigned_to,
            due_date=payload.due_date,
            disposition=payload.disposition,
            remediation_action=payload.remediation_action,
            actor=payload.actor,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc


@app.post("/api/v1/cases/{case_id}/evidence", status_code=201, dependencies=[Depends(_require_api_key)])
async def api_add_evidence(
    case_id: str,
    file: UploadFile = File(...),
    actor: str = Query(default="API Operator", min_length=1, max_length=120),
) -> dict[str, Any]:
    content = await file.read()
    try:
        return add_evidence(
            case_id,
            filename=file.filename or "evidence.bin",
            content=content,
            mime_type=file.content_type or "application/octet-stream",
            actor=actor,
        )
    except ValueError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc


@app.get("/api/v1/cases/{case_id}/evidence/{evidence_id}/verify", dependencies=[Depends(_require_api_key)])
def api_verify_evidence(case_id: str, evidence_id: str) -> dict[str, Any]:
    items = [item for item in list_evidence(case_id) if item["evidence_id"] == evidence_id]
    if not items:
        raise HTTPException(status_code=404, detail="Evidence item not found.")
    verified = verify_evidence_integrity(items[0])
    return {"evidence_id": evidence_id, "verified": verified}
