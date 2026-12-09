# AuditGuard: Continuous Audit & Compliance Engine

A continuous transaction monitoring, policy compliance detection, and audit evidence workbench built with Python and Streamlit.

## Core Features

- **Data Ingestion & Quality Gate**: Switch directly on the main page between **Synthetic Demo Data** (200 transactions) and **Upload Transaction CSV** (up to 25 MB) with automatic column mapping, date/amount validation, duplicate detection, and blocking error reports.
- **Deterministic Policy Engine (`T&E-2026.1`)**: Versioned rule evaluation with rule IDs, citations, severity levels, and point values.
- **Anomaly & Behavioral Risk Scoring**: Combines `IsolationForest` amount outlier detection with behavioral control signals (high-value threshold, weekend activity, pending/rejected approvals, `>= 3x` employee average, possible duplicates, split transactions, and rare merchants) into an explainable `0–100` risk score.
- **Human-Readable Analytics**: Side-by-side Plotly bar charts (*Transactions by Risk Level* and *Flagged Spending by Category*) plus a detailed *Date vs Amount* timeline and rule-flags breakdown table.
- **Audit Findings & Workpaper Export**: Clean transaction summary cards and 5-C audit findings (*Criteria, Condition, Cause, Consequence, Corrective Action*) exportable to **Markdown** (`.md`), **CSV** (`.csv`), and **PDF** (`.pdf` via ReportLab).
- **Case Management & Evidence Custody**: Persistent case lifecycle (`Open`, `In Review`, `Closed`, `Accepted Exception`), immutable transaction snapshots, append-only audit trails, and evidence attachments (max 10 MB) with SHA-256 integrity verification.
- **Configurable Production Backends**: Runs locally with SQLite and filesystem storage by default, and automatically switches to **PostgreSQL** (`DATABASE_URL`), **Amazon S3** (`S3_BUCKET` with AES-256 SSE), and **OIDC / Passcode Authentication** (`[auth]` / `OIDC_*` / `APP_ACCESS_KEY`) when configured.

## Quick Start

### Prerequisites

- Python 3.10+
- `pip`

### Installation & Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Or run the included PowerShell launcher:

```powershell
.\run_demo.ps1
```

Open [http://localhost:8550](http://localhost:8550) in your browser (configured in `.streamlit/config.toml`).

## Environment & Secrets Configuration

Secrets and optional backend settings can be placed in **`.env`** (gitignored) or **`.streamlit/secrets.toml`** (gitignored):

- `OPENAI_API_KEY` / `OPENAI_MODEL` — Optional server-side key for LLM-assisted finding drafting (otherwise standard rule-based templates are used).
- `APP_ACCESS_KEY` — Optional passcode gate for app sign-in (with 5-attempt lockout).
- `DATABASE_URL` — PostgreSQL connection string (`postgresql://...`). Requires `psycopg[binary]` or `psycopg2`.
- `S3_BUCKET`, `S3_PREFIX`, `AWS_REGION`, `S3_ENDPOINT_URL` — S3 evidence storage. Requires `boto3`.
- `OIDC_ISSUER`, `OIDC_CLIENT_ID` (or Streamlit `[auth]` in `.streamlit/secrets.toml`) — OIDC authentication.

See `.env` and `.streamlit/secrets.toml.example` for templates.

## Policy Rules (`T&E-2026.1`)

- **TNE-001 (High, 45 pts)**: Meal cap: `$50` per meal.
- **TNE-002 (High, 45 pts)**: Hotel cap: `$250` per night.
- **TNE-003 (Critical, 70 pts)**: Alcohol: strictly prohibited on expense claims.
- **TNE-004 (High, 45 pts)**: Hardware purchases require pre-approval.
- **TNE-005 (High, 45 pts)**: Client entertainment must be pre-approved for amounts exceeding `$300`.

## Project Structure

```text
Transaction_Audit-Compliance-Engine/
├── streamlit_app.py              # Streamlit UI, auth gate, charts, findings & exports
├── api_server.py                 # FastAPI backend data server
├── api/
│   └── index.py                  # Vercel serverless FastAPI entrypoint
├── vercel.json                   # Vercel routing configuration
├── data_quality.py               # CSV schema mapping and validation checks
├── policy_engine.py              # Versioned T&E policy rules and citations
├── risk_scoring.py               # Explainable 0–100 risk score and control drivers
├── case_repository.py            # SQLite / PostgreSQL cases & local / S3 evidence custody
├── reporting.py                  # ReportLab PDF audit workpaper generator
├── runtime_config.py             # Env / .env / Streamlit secrets & deployment status
├── sample_transactions.csv       # Sample CSV for testing upload and mapping
├── run_demo.ps1                  # Windows PowerShell venv + Streamlit launcher
├── requirements.txt              # Python dependencies
├── Dockerfile                    # Multi-stage non-root container build (port 8501)
├── .env                          # Local environment variables (gitignored)
├── .gitignore                    # Excludes .venv, __pycache__, data, .env, secrets.toml
├── .streamlit/
│   ├── config.toml               # Server port (8550), CORS/XSRF, upload limit, light theme
│   └── secrets.toml.example      # Template for secrets and OIDC configuration
├── .github/workflows/ci.yml      # GitHub Actions CI (unittest + compileall)
├── data/                         # Local SQLite DB (auditguard.db) and evidence files
└── tests/
    ├── test_app_helpers.py       # Redaction, CSV formula sanitization, security, AppTest UI
    ├── test_case_repository.py   # Case lifecycle and SHA-256 evidence custody
    ├── test_data_quality.py      # Column mapping and validation blocking
    ├── test_policy_engine.py     # Deterministic policy rule evaluation
    ├── test_production_backends.py # PostgreSQL, S3, and OIDC status tests (mocked)
    ├── test_reporting.py         # PDF workpaper generation
    └── test_risk_scoring.py      # Policy and behavioral risk scoring
```

## Security Controls

- **Server & Transport**: CORS and XSRF protection enabled (`enableCORS = true`, `enableXsrfProtection = true`), 25 MB upload limit, telemetry disabled.
- **Authentication**: Supports OIDC (`st.login()` / reverse-proxy headers) and constant-time passcode login (`APP_ACCESS_KEY`) with brute-force attempt lockout.
- **CSV & Upload Safety**: 25 MB CSV limit, formula-injection neutralisation (`=`, `+`, `-`, `@`) on CSV exports, evidence file extension allowlist (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.csv`, `.xlsx`, `.docx`, `.txt`), 10 MB evidence limit, and path-traversal guards.
- **Privacy & Integrity**: PII redaction (email/phone and `Employee_ID` removal) before external AI calls; SHA-256 checksums and append-only audit trail for all case evidence.

## Testing

Run the full test suite and bytecode check:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q app.py case_repository.py data_quality.py policy_engine.py reporting.py risk_scoring.py runtime_config.py
```

## Docker

```bash
docker build -t auditguard .
docker run -p 8501:8501 -v audit-data:/app/data auditguard
```
