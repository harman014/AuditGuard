"""Runtime environment and production backend configuration for AuditGuard.

Reads optional production settings from environment variables or Streamlit secrets:
  - PostgreSQL: DATABASE_URL (postgres:// or postgresql://)
  - S3:         S3_BUCKET (plus optional S3_PREFIX, AWS_REGION, S3_ENDPOINT_URL)
  - OIDC:       Streamlit [auth] in secrets.toml, or OIDC_ISSUER + OIDC_CLIENT_ID

When a setting is omitted, the application falls back to local SQLite, local
filesystem evidence storage, and demo-mode reviewer identity.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

ENV_FILE = Path(__file__).parent / ".env"


def _read_dotenv_value(key: str) -> str:
    """Read a key from .env if present (without overriding real environment variables)."""
    if not ENV_FILE.is_file():
        return ""
    try:
        for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == key:
                return v.strip().strip('"').strip("'")
    except OSError:
        return ""
    return ""


def get_setting(key: str, default: str = "") -> str:
    """Read a configuration value from env vars, .env file, or Streamlit secrets."""
    env_val = os.getenv(key, "").strip()
    if env_val:
        return env_val
    dotenv_val = _read_dotenv_value(key)
    if dotenv_val:
        return dotenv_val
    try:
        import streamlit as st

        secret_val = st.secrets.get(key, "")
        if secret_val is not None:
            text = str(secret_val).strip()
            if text:
                return text
    except Exception:
        pass
    return default


def get_database_url() -> str | None:
    """Return a PostgreSQL connection URL if configured, otherwise None."""
    url = get_setting("DATABASE_URL")
    if url.startswith(("postgresql://", "postgres://")):
        return url
    return None


def get_s3_config() -> dict[str, str] | None:
    """Return S3 storage settings if S3_BUCKET is configured, otherwise None."""
    bucket = get_setting("S3_BUCKET")
    if not bucket:
        return None
    prefix = get_setting("S3_PREFIX", "auditguard/evidence").strip("/")
    return {
        "bucket": bucket,
        "prefix": prefix,
        "region": get_setting("AWS_REGION"),
        "endpoint_url": get_setting("S3_ENDPOINT_URL"),
    }


def has_streamlit_oidc_secrets() -> bool:
    """Return True if Streamlit's native [auth] OIDC configuration is present."""
    try:
        import streamlit as st

        auth_section = st.secrets.get("auth")
        return bool(auth_section and auth_section.get("client_id"))
    except Exception:
        return False


def get_oidc_config() -> dict[str, Any]:
    """Return OIDC configuration status from Streamlit [auth] or env vars."""
    streamlit_native = has_streamlit_oidc_secrets()
    issuer = get_setting("OIDC_ISSUER")
    client_id = get_setting("OIDC_CLIENT_ID")
    configured = streamlit_native or bool(issuer and client_id)
    return {
        "configured": configured,
        "streamlit_native": streamlit_native,
        "issuer": issuer,
        "client_id": client_id,
    }


def get_deployment_status() -> dict[str, Any]:
    """Summarize which production backends are active vs running in local/demo mode."""
    pg_enabled = get_database_url() is not None
    s3_enabled = get_s3_config() is not None
    oidc_enabled = get_oidc_config()["configured"]

    missing: list[str] = []
    if not pg_enabled:
        missing.append("PostgreSQL (set DATABASE_URL)")
    if not s3_enabled:
        missing.append("S3 evidence storage (set S3_BUCKET)")
    if not oidc_enabled:
        missing.append("OIDC authentication (configure [auth] in secrets.toml or OIDC_ISSUER + OIDC_CLIENT_ID)")

    return {
        "database": "PostgreSQL" if pg_enabled else "SQLite (Local)",
        "storage": "Amazon S3" if s3_enabled else "Local Filesystem",
        "auth": "OIDC" if oidc_enabled else "Demo Mode",
        "pg_enabled": pg_enabled,
        "s3_enabled": s3_enabled,
        "oidc_enabled": oidc_enabled,
        "is_production_ready": pg_enabled and s3_enabled and oidc_enabled,
        "missing": missing,
    }
