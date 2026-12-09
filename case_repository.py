"""SQLite-backed case management and evidence custody for AuditGuard.

Provides persistence for audit cases, evidence files, and an immutable audit trail.
All data at rest uses SQLite with foreign-key enforcement; evidence files are
stored on the local filesystem with SHA-256 integrity fingerprints.

For production deployments, replace SQLite with a managed PostgreSQL instance and
move evidence to object storage (S3/Azure Blob/GCS) with server-side encryption.
"""

from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import os
import re
import sqlite3
from pathlib import Path
from uuid import uuid4

from typing import Any

from runtime_config import get_database_url, get_s3_config

DATA_DIR = Path("/tmp/auditguard") if os.getenv("VERCEL") else (Path(__file__).parent / "data")
DEFAULT_DB_PATH = DATA_DIR / "auditguard.db"
DEFAULT_EVIDENCE_DIR = DATA_DIR / "evidence"

VALID_STATUSES = ("Open", "In Review", "Closed", "Accepted Exception")
ALLOWED_EVIDENCE_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".csv", ".xlsx", ".docx", ".txt"}


def _validate_evidence_magic_bytes(ext: str, content: bytes) -> None:
    """Verify file header bytes match the declared extension to block disguised executables."""
    if content.startswith((b"MZ", b"\x7fELF")):
        raise ValueError("Executable binaries are not permitted as evidence.")
    if ext == ".pdf" and not content.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF file header.")
    if ext == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid PNG file header.")
    if ext in {".jpg", ".jpeg"} and not content.startswith(b"\xff\xd8\xff"):
        raise ValueError("Invalid JPEG file header.")
    if ext in {".xlsx", ".docx"} and not content.startswith(b"PK\x03\x04"):
        raise ValueError("Invalid Office document header.")
    if ext in {".csv", ".txt"} and b"\x00" in content:
        raise ValueError("Text/CSV evidence cannot contain binary null bytes.")


def _active_database_url(db_path: Path | str) -> str | None:
    """Use PostgreSQL when db_path is the default path and DATABASE_URL is set."""
    if isinstance(db_path, str) and db_path.startswith(("postgresql://", "postgres://")):
        return db_path
    if Path(db_path) == DEFAULT_DB_PATH:
        return get_database_url()
    return None


def _active_s3_config(evidence_dir: Path | str) -> dict[str, str] | None:
    """Use S3 when evidence_dir is the default path and S3_BUCKET is set."""
    if Path(evidence_dir) == DEFAULT_EVIDENCE_DIR:
        return get_s3_config()
    return None


def _connect_postgres(database_url: str) -> tuple[Any, bool]:
    """Connect to PostgreSQL using psycopg (v3) or psycopg2. Returns (conn, is_psycopg3)."""
    try:
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(database_url, row_factory=dict_row), True
    except ImportError:
        pass
    try:
        import psycopg2
        from psycopg2.extras import RealDictCursor

        return psycopg2.connect(database_url, cursor_factory=RealDictCursor), False
    except ImportError as exc:
        raise RuntimeError(
            "PostgreSQL is configured via DATABASE_URL, but neither 'psycopg' nor 'psycopg2' is installed."
        ) from exc


class _DBSession:
    """Unified thin database session over SQLite or PostgreSQL."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        pg_url = _active_database_url(db_path)
        self.is_postgres = pg_url is not None
        if pg_url is not None:
            self.conn, self._is_psycopg3 = _connect_postgres(pg_url)
        else:
            path = Path(db_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            self.conn = conn
            self._is_psycopg3 = False

    def _sql(self, query: str) -> str:
        return query.replace("?", "%s") if self.is_postgres else query

    def execute(self, query: str, params: tuple[Any, ...] = ()) -> Any:
        sql = self._sql(query)
        if self.is_postgres:
            cur = self.conn.cursor()
            cur.execute(sql, params)
            return cur
        return self.conn.execute(sql, params)

    def fetchone(self, query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        cur = self.execute(query, params)
        row = cur.fetchone()
        if self.is_postgres:
            cur.close()
        return dict(row) if row else None

    def fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        cur = self.execute(query, params)
        rows = cur.fetchall()
        if self.is_postgres:
            cur.close()
        return [dict(r) for r in rows]

    def commit(self) -> None:
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()


def _get_s3_client(s3_config: dict[str, str]) -> Any:
    try:
        import boto3
    except ImportError as exc:
        raise RuntimeError(
            "S3 evidence storage is configured via S3_BUCKET, but 'boto3' is not installed."
        ) from exc
    kwargs: dict[str, Any] = {}
    if s3_config.get("region"):
        kwargs["region_name"] = s3_config["region"]
    if s3_config.get("endpoint_url"):
        kwargs["endpoint_url"] = s3_config["endpoint_url"]
    return boto3.client("s3", **kwargs)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _connect(db_path: Path | str = DEFAULT_DB_PATH) -> _DBSession:
    """Open a database session (PostgreSQL if configured, otherwise SQLite)."""
    return _DBSession(db_path)


def initialize_database(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    """Create all required tables if they do not already exist.

    Tables:
      - cases: one row per audit case (immutable transaction snapshot, status, due date, etc.)
      - audit_events: append-only log of every case update/attachment action
      - evidence: metadata and storage references for uploaded evidence files
    """
    with closing(_connect(db_path)) as session:
        event_id_col = "SERIAL PRIMARY KEY" if session.is_postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
        statements = (
            """
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                transaction_id TEXT NOT NULL UNIQUE,
                policy_version TEXT NOT NULL,
                policy_rule_ids TEXT NOT NULL DEFAULT '',
                risk_score INTEGER NOT NULL,
                risk_level TEXT NOT NULL,
                risk_drivers TEXT NOT NULL,
                transaction_snapshot TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Open', 'In Review', 'Closed', 'Accepted Exception')),
                assigned_to TEXT NOT NULL DEFAULT '',
                due_date TEXT NOT NULL,
                disposition TEXT NOT NULL DEFAULT '',
                remediation_action TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,
            f"""
            CREATE TABLE IF NOT EXISTS audit_events (
                event_id {event_id_col},
                case_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                actor TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(case_id) REFERENCES cases(case_id) ON DELETE CASCADE
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS evidence (
                evidence_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                byte_size INTEGER NOT NULL,
                sha256 TEXT NOT NULL,
                uploaded_by TEXT NOT NULL,
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY(case_id) REFERENCES cases(case_id) ON DELETE CASCADE
            )
            """,
        )
        for stmt in statements:
            session.execute(stmt)
        session.commit()


def _record_event(
    session: _DBSession,
    case_id: str,
    event_type: str,
    actor: str,
    details: str = "",
) -> None:
    """Append an audit event to the case's audit trail."""
    session.execute(
        "INSERT INTO audit_events (case_id, event_type, actor, details, created_at) VALUES (?, ?, ?, ?, ?)",
        (case_id, event_type, actor.strip() or "System", details, _utc_now()),
    )


def _due_date_for(risk_level: str) -> str:
    """Return an ISO-format due-date string based on the case risk level."""
    days: dict[str, int] = {"Critical": 7, "High": 14, "Moderate": 30, "Low": 45}
    return (date.today() + timedelta(days=days.get(risk_level, 30))).isoformat()


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row else None


def _safe_filename(filename: str) -> str:
    """Sanitise a filename by replacing non‑alphanumeric characters with underscores."""
    basename = Path(filename).name
    clean = re.sub(r"[^A-Za-z0-9._-]", "_", basename).strip("._")
    return clean or "evidence.bin"


def create_case(
    transaction: dict[str, Any],
    actor: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Create one durable case per transaction, preserving the source snapshot.

    If a case already exists for the same transaction_id, the existing record
    is returned (idempotent operation).
    """
    initialize_database(db_path)
    transaction_id = str(transaction["Transaction_ID"])
    with closing(_connect(db_path)) as session:
        existing = session.fetchone(
            "SELECT * FROM cases WHERE transaction_id = ?", (transaction_id,)
        )
        if existing:
            return existing

        case_id = f"CASE-{uuid4().hex[:10].upper()}"
        now = _utc_now()
        snapshot = json.dumps(transaction, default=str, sort_keys=True)
        session.execute(
            """
            INSERT INTO cases (
                case_id, transaction_id, policy_version, policy_rule_ids, risk_score, risk_level,
                risk_drivers, transaction_snapshot, status, assigned_to, due_date, disposition,
                remediation_action, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open', '', ?, '', '', ?, ?)
            """,
            (
                case_id,
                transaction_id,
                str(transaction.get("policy_version", "Unknown")),
                str(transaction.get("policy_rule_ids", "")),
                int(transaction.get("risk_score", 0)),
                str(transaction.get("risk_level", "Low")),
                str(transaction.get("risk_drivers", "")),
                snapshot,
                _due_date_for(str(transaction.get("risk_level", "Low"))),
                now,
                now,
            ),
        )
        _record_event(session, case_id, "Case created", actor, "Case created from transaction monitoring queue.")
        session.commit()
        return session.fetchone("SELECT * FROM cases WHERE case_id = ?", (case_id,)) or {}


def list_cases(db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all cases ordered by risk level (Critical first), then due date, then creation date."""
    initialize_database(db_path)
    with closing(_connect(db_path)) as session:
        return session.fetchall(
            "SELECT * FROM cases ORDER BY "
            "CASE risk_level WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Moderate' THEN 3 ELSE 4 END, "
            "due_date, created_at DESC"
        )


def get_case(case_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any] | None:
    """Retrieve a single case by its case_id, or None if not found."""
    initialize_database(db_path)
    with closing(_connect(db_path)) as session:
        return session.fetchone("SELECT * FROM cases WHERE case_id = ?", (case_id,))


def update_case(
    case_id: str,
    *,
    status: str,
    assigned_to: str,
    due_date: date | str,
    disposition: str,
    remediation_action: str,
    actor: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    """Update an existing case with new metadata and record the change in the audit trail."""
    if status not in VALID_STATUSES:
        raise ValueError("Invalid case status.")
    if not get_case(case_id, db_path):
        raise ValueError("Case not found.")
    due_date_text = due_date.isoformat() if isinstance(due_date, date) else str(due_date)
    with closing(_connect(db_path)) as session:
        session.execute(
            "UPDATE cases SET status = ?, assigned_to = ?, due_date = ?, disposition = ?, remediation_action = ?, updated_at = ? WHERE case_id = ?",
            (status, assigned_to.strip(), due_date_text, disposition.strip(), remediation_action.strip(), _utc_now(), case_id),
        )
        _record_event(
            session,
            case_id,
            "Case updated",
            actor,
            f"Status set to {status}; assigned to {assigned_to.strip() or 'Unassigned'}.",
        )
        session.commit()
        return session.fetchone("SELECT * FROM cases WHERE case_id = ?", (case_id,)) or {}


def _safe_evidence_path(evidence: dict[str, Any], evidence_dir: Path | str = DEFAULT_EVIDENCE_DIR) -> Path:
    """Return the filesystem path where an evidence file is stored."""
    path = Path(evidence_dir) / str(evidence["stored_filename"])
    return path


def add_evidence(
    case_id: str,
    *,
    filename: str,
    content: bytes,
    mime_type: str,
    actor: str,
    db_path: Path | str = DEFAULT_DB_PATH,
    evidence_dir: Path | str = DEFAULT_EVIDENCE_DIR,
) -> dict[str, Any]:
    """Store evidence with custody metadata and a SHA-256 integrity fingerprint.

    Validates that the content is non-empty and under the 10 MB size limit.
    Writes the file to disk and records its SHA-256 hash, MIME type, size, and
    custody metadata in the evidence table.
    """
    if not content:
        raise ValueError("Evidence file is empty.")
    if len(content) > 10 * 1024 * 1024:
        raise ValueError("Evidence exceeds the 10 MB upload limit.")
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EVIDENCE_EXTENSIONS:
        raise ValueError(f"Unsupported evidence file type: {ext or 'none'}.")
    _validate_evidence_magic_bytes(ext, content)
    if not get_case(case_id, db_path):
        raise ValueError("Case not found.")
    evidence_id = f"EVD-{uuid4().hex[:12].upper()}"
    safe_name = _safe_filename(filename)
    fingerprint = sha256(content).hexdigest()
    resolved_mime = mime_type or "application/octet-stream"

    s3_config = _active_s3_config(evidence_dir)
    destination: Path | None = None
    s3_client: Any = None
    if s3_config is not None:
        prefix = s3_config.get("prefix", "")
        stored_filename = f"{prefix}/{case_id}/{evidence_id}_{safe_name}".lstrip("/")
        s3_client = _get_s3_client(s3_config)
        s3_client.put_object(
            Bucket=s3_config["bucket"],
            Key=stored_filename,
            Body=content,
            ContentType=resolved_mime,
            ServerSideEncryption="AES256",
        )
    else:
        stored_filename = f"{evidence_id}_{safe_name}"
        directory = Path(evidence_dir)
        directory.mkdir(parents=True, exist_ok=True)
        destination = directory / stored_filename
        destination.write_bytes(content)

    try:
        with closing(_connect(db_path)) as session:
            session.execute(
                "INSERT INTO evidence (evidence_id, case_id, original_filename, stored_filename, mime_type, byte_size, sha256, uploaded_by, uploaded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    evidence_id,
                    case_id,
                    safe_name,
                    stored_filename,
                    resolved_mime,
                    len(content),
                    fingerprint,
                    actor.strip() or "System",
                    _utc_now(),
                ),
            )
            _record_event(session, case_id, "Evidence attached", actor, f"{safe_name} | SHA-256: {fingerprint}")
            session.commit()
            return session.fetchone("SELECT * FROM evidence WHERE evidence_id = ?", (evidence_id,)) or {}
    except Exception:
        if s3_client is not None and s3_config is not None:
            try:
                s3_client.delete_object(Bucket=s3_config["bucket"], Key=stored_filename)
            except Exception:
                pass
        if destination is not None:
            destination.unlink(missing_ok=True)
        raise


def list_evidence(case_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all evidence items for a given case, ordered by upload date (newest first)."""
    initialize_database(db_path)
    with closing(_connect(db_path)) as session:
        return session.fetchall("SELECT * FROM evidence WHERE case_id = ? ORDER BY uploaded_at DESC", (case_id,))


def read_evidence(evidence: dict[str, Any], evidence_dir: Path | str = DEFAULT_EVIDENCE_DIR) -> bytes | None:
    """Read the raw bytes of an evidence file from S3 or local disk, or return None if missing."""
    s3_config = _active_s3_config(evidence_dir)
    if s3_config is not None:
        s3_client = _get_s3_client(s3_config)
        try:
            response = s3_client.get_object(Bucket=s3_config["bucket"], Key=str(evidence["stored_filename"]))
            return response["Body"].read()
        except Exception as exc:
            error_code = getattr(exc, "response", {}).get("Error", {}).get("Code")
            if error_code in ("NoSuchKey", "404", "NotFound"):
                return None
            raise
    base_dir = Path(evidence_dir).resolve()
    path = (base_dir / str(evidence["stored_filename"])).resolve()
    if base_dir not in path.parents:
        raise ValueError("Invalid evidence storage path.")
    return path.read_bytes() if path.is_file() else None


def verify_evidence_integrity(evidence: dict[str, Any], evidence_dir: Path | str = DEFAULT_EVIDENCE_DIR) -> bool | None:
    """Verify the SHA-256 fingerprint of an evidence file against its stored hash.

    Returns:
      - True:   hash matches (integrity verified)
      - False:  hash mismatch (file may have been tampered with or corrupted)
      - None:   the physical file could not be found on disk
    """
    content = read_evidence(evidence, evidence_dir)
    if content is None:
        return None
    return sha256(content).hexdigest() == evidence["sha256"]


def list_audit_events(case_id: str, db_path: Path | str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all audit events for a given case, ordered most recent first."""
    initialize_database(db_path)
    with closing(_connect(db_path)) as session:
        return session.fetchall("SELECT * FROM audit_events WHERE case_id = ? ORDER BY event_id DESC", (case_id,))