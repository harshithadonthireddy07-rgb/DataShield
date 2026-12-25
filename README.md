# DataShield — Smart Data Masking System for PII Protection

**ZENITH 2K26 · Problem Statement `BFSI-01` · Team Ignite (`ZE26B12`, MLR Institute of Technology)**

- **Live Demo:** [DataShield on Streamlit Cloud](https://datashield4all.streamlit.app/)
- **Architecture:** Streamlit Thin Client + FastAPI Security Gateway + Read-Only Target DB (SQLite / PostgreSQL) + Metadata DB

---

## Project Contributors

DataShield was developed collaboratively by the hackathon team. Project contributors:

- [Harshitha Donthireddy](https://github.com/harshithadonthireddy07-rgb)
- [Siri Chandana](https://github.com/siri-004)

## 1. What DataShield Does & Problem It Solves

Banks and financial institutions store sensitive Personally Identifiable Information (`PII_HIGH`) and confidential financial records (`FINANCIAL_CONFIDENTIAL`) across interconnected database tables. Internal teams—customer support, analysts, auditors, and administrators—need to query the same database, yet returning raw sensitive values to every role creates severe privacy and compliance risks. Duplicating masked database copies or mutating source tables is operationally fragile and error-prone.

**DataShield** is a role-aware dynamic data masking gateway that sits between users and the bank database:
- **Discovers & Tags Sensitive Columns:** Scans schema metadata and bounded sample rows (`LIMIT 25`) using deterministic regex and banking dictionaries to propose `PII_HIGH`, `FINANCIAL_CONFIDENTIAL`, or `PUBLIC` tags with human-in-the-loop review.
- **Masks Query Results Dynamically by Role:** Evaluates server-resolved RBAC policies (`ALLOW`, `REDACT`, `PARTIAL_MASK`, `HMAC_PSEUDONYM`, `NUMERIC_BUCKET`, `NUMERIC_ROUND`, `DENY`) in-memory before returning JSON—**never modifying or copying the underlying source database**.
- **Prevents Bypass & Inference Attacks:** Parses queries with SQLGlot (`SELECT`-only), resolves alias/join lineage, enforces query timeouts and row limits, and blocks `WHERE`/`ORDER BY`/`GROUP BY`/`HAVING`/`JOIN ON` on restricted columns.
- **Fail-Closed Compliance Audit Trail:** Records every allowed, masked, denied, and admin-governance event without ever logging raw PII or secrets.

---

## 2. System Architecture & Main Components

```mermaid
flowchart TB
    User["Admin / Support / Analyst / Auditor"] --> UI["Streamlit Thin Client (frontend/)"]
    UI -->|"HTTP + JSON (Bearer JWT)"| API["FastAPI Security Gateway (backend/app/)"]

    subgraph Gateway["FastAPI Modular Monolith"]
        Auth["Argon2id + JWT Auth & Server-Side RBAC"]
        Scanner["Bounded Schema Scanner & Deterministic Classifier"]
        Policy["Deny-Wins Policy Engine"]
        SQL["SQLGlot AST Validator, Lineage & Inference Guard"]
        Mask["In-Memory Dynamic Masking Engine"]
        Audit["Atomic Fail-Closed Audit Service"]
    end

    API --> Gateway
    Gateway -->|"Read-Only SQLAlchemy + Timeout"| TargetDB[("Target Bank DB\n(SQLite / PostgreSQL)")]
    Gateway -->|"Read/Write SQLAlchemy"| MetaDB[("DataShield Metadata DB\n(Users, Roles, Scans, Policies, Audits)")]
```

### Main Components & File Map
| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **API & Auth Routers** | `backend/app/api/v1/` (`auth.py`, `sources.py`, `discovery.py`, `classifications.py`, `policies.py`, `queries.py`, `audit.py`) | Request validation, server-side RBAC enforcement (`require_roles`), and HTTP boundary. |
| **Auth & Security** | `backend/app/core/security.py`, `config.py`, `logging.py` | Argon2id password hashing, short-lived JWTs, login rate limiting, secret-redacting logger. |
| **Database Engines** | `backend/app/db/target_engine.py`, `metadata_engine.py`, `metadata_models.py` | Strict read-only target engine (`PRAGMA query_only = ON` / `READ ONLY` + timeouts) separate from the 8-table metadata DB. |
| **Discovery & Classifier** | `backend/app/services/schema_scanner.py`, `classifier.py` | Bounded sampling (`LIMIT 25`), SHA-256 schema fingerprinting, deterministic regex/dictionary tagging. |
| **Policy & Lineage Guard** | `backend/app/services/policy_engine.py`, `sql_validator.py`, `column_lineage.py` | `COLUMN > TAG` precedence, multi-role deny-wins, unreviewed default-`DENY`, SQLGlot AST allowlist, and inference blocking. |
| **Masking & Execution** | `backend/app/services/masking_engine.py`, `query_executor.py` | 6 pre-approved templates, constrained query builder, and in-memory masking transforms. |
| **Fail-Closed Audit** | `backend/app/services/audit_service.py` | Atomic write+audit transactions and raw-PII-free audit logging (`ALLOWED`, `MASKED`, `DENIED`, `ADMIN_*`). |
| **Streamlit Frontend** | `frontend/app.py`, `frontend/views/`, `frontend/components/`, `frontend/styles/` | Thin HTTP client with role-filtered `st.navigation`, Admin governance pages, Query Workbench, and Audit Explorer. |
| **Seed & Utility Scripts** | `scripts/seed_demo.py`, `inspect_saffron_schema.py`, `load_saffron_to_postgres.py` | Idempotent demo seeding, read-only schema inspection, and PostgreSQL data loader. |

### Core API Endpoints
| Group | Endpoints | Purpose |
| :--- | :--- | :--- |
| **Operational & Auth** | `GET /health`, `POST /api/v1/auth/login`, `GET /api/v1/me` | Health check, Argon2id + JWT authentication, server-side role resolution |
| **Data Sources & Discovery** | `GET /api/v1/sources`, `POST /api/v1/sources/{id}/test`, `POST /api/v1/sources/{id}/scan` | Read-only connectivity check and bounded schema/sample scanning |
| **Scans & Classifications** | `GET /api/v1/scans`, `GET /api/v1/scans/{id}`, `GET /api/v1/scans/{a}/compare/{b}`, `POST /api/v1/scans/{id}/bulk-approve`, `PATCH /api/v1/classifications/{id}` | Scan history, schema drift comparison, and human-in-the-loop tag review |
| **Policies & Verification** | `GET /api/v1/policies`, `POST /api/v1/policies`, `POST /api/v1/policies/simulate`, `POST /api/v1/policies/verify` | RBAC masking policy management, dry-run simulation, and security verification |
| **Query Gateway** | `GET /api/v1/queries/templates`, `POST /api/v1/queries/execute` | AST-validated `SELECT`-only execution with in-memory dynamic masking |
| **Compliance Audit** | `GET /api/v1/audit` | Fail-closed, raw-PII-free audit log explorer |

### Repository Structure
```text
DataShield/
├── backend/app/            # FastAPI gateway (api/v1, core, db, schemas, services)
├── frontend/               # Streamlit multi-page thin client (app.py, views/, components/, styles/)
├── scripts/                # seed_demo.py, inspect_saffron_schema.py, load_saffron_to_postgres.py
├── tests/                  # unit/, integration/, security/ (92 automated tests)
├── docs/                   # Architecture, requirements, ADRs, and test reports
├── data/.gitkeep           # Local synthetic DB directory (saffron_bank.db is gitignored)
├── Dockerfile.backend      # FastAPI container (supports dynamic $PORT & SEED_ON_STARTUP)
├── Dockerfile.frontend     # Streamlit container (supports dynamic $PORT)
├── docker-compose.yml      # Local multi-container stack
├── render.yaml             # Render Blueprint for FastAPI backend + Neon Postgres
├── pyproject.toml          # Pytest & Ruff configuration
├── requirements.txt        # Production runtime dependencies
└── requirements-dev.txt    # Runtime + test/lint dependencies
```

---

## 3. How to Run It (Environment Variables & Data Location)

### Data Location
- Place the event-provided synthetic **Saffron Bank** SQLite database at:
  ```text
  data/saffron_bank.db
  ```
  *(The `data/` directory is gitignored so synthetic/local database files are never committed.)*
- To optionally load `data/saffron_bank.db` (9 tables, 129,260 rows) into a local PostgreSQL instance:
  ```powershell
  $env:POSTGRES_LOADER_URL="postgresql+psycopg://<admin_user>:<password>@127.0.0.1:5433/saffron_bank"
  .\.venv\Scripts\python.exe -m scripts.load_saffron_to_postgres
  ```

### Environment Variables (`.env`)
Copy `.env.example` to `.env` before running:

| Variable | Default / Example | Purpose |
| :--- | :--- | :--- |
| `APP_ENV` | `development` | Runtime environment name |
| `API_HOST` / `API_PORT` | `127.0.0.1` / `8000` | FastAPI bind host and port |
| `METADATA_DATABASE_URL` | `sqlite:///./datashield_metadata.db` | DataShield metadata DB (users, roles, scans, policies, audits) |
| `TARGET_DATABASE_URL` | `sqlite:///./data/saffron_bank.db` | Primary read-only target SQLite database |
| `POSTGRES_TARGET_DATABASE_URL` | `postgresql+psycopg://datashield_ro:...@127.0.0.1:5433/saffron_bank` | Optional read-only PostgreSQL target database |
| `JWT_SECRET_KEY` | *(set strong random hex)* | Signing key for Bearer JWTs |
| `JWT_EXPIRE_MINUTES` | `30` | JWT lifetime in minutes |
| `HMAC_SECRET_KEY` | *(set strong random hex)* | Server-side secret key for `HMAC_PSEUDONYM` |
| `CORS_ORIGINS` | `http://localhost:8501,http://127.0.0.1:8501` | Allowed Streamlit frontend origins |
| `MAX_QUERY_ROWS` | `500` | Maximum rows returned per query |
| `QUERY_TIMEOUT_SECONDS` | `10` | Enforced DB query timeout (SQLite & PostgreSQL) |
| `ALLOW_RAW_SQL` | `false` | Keeps `/api/v1/queries/execute` limited to templates & builder |

### Local Quickstart
1. **Create virtual environment & install dependencies:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   ```
2. **Create local demo accounts and baseline policies:**
   ```powershell
   .\.venv\Scripts\python.exe -m scripts.seed_demo
   ```
   The script seeds the documented demo roles for local development. Use demo credentials only locally; never reuse them for real accounts or deploy them to a public service.
3. **Start FastAPI backend & Streamlit frontend (2 terminals):**
   ```powershell
   # Terminal 1 — FastAPI Security Gateway (http://127.0.0.1:8000)
   .\.venv\Scripts\uvicorn.exe backend.app.main:app --reload

   # Terminal 2 — Streamlit UI (http://localhost:8501)
   .\.venv\Scripts\streamlit.exe run frontend/app.py
   ```
4. **Docker Compose (Optional):**
   ```powershell
   docker compose up --build
   ```
5. **Cloud Deployment (Neon Postgres + Render + Streamlit Cloud):**
   - **Databases:** Load `data/saffron_bank.db` into a PostgreSQL database (e.g., Neon) using `scripts/load_saffron_to_postgres.py` and configure a read-only role for `POSTGRES_TARGET_DATABASE_URL`.
   - **Backend (Render):** Deploy via [render.yaml](render.yaml) (`SEED_ON_STARTUP="true"`, `METADATA_DATABASE_URL`, `POSTGRES_TARGET_DATABASE_URL`, `CORS_ORIGINS`).
   - **Frontend (Streamlit Community Cloud):** Deploy `frontend/app.py` with `DATASHIELD_API_URL` set in Streamlit Secrets (live instance: https://datashield4all.streamlit.app/).

---

## 4. How to Run Tests

Run the linter and full automated test suite (unit, integration, and security tests). For the documented test plan and results, see [Test Plan and Results](docs/06-testing/TEST_PLAN_AND_RESULTS.md).
```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -v
```

### Test Suite Coverage
- **`tests/unit/`:** Classifier rules, masking functions & `NULL`/edge cases, deny-wins policy engine, frontend DB-isolation & navigation guards, idempotent demo seeding.
- **`tests/integration/`:** Read-only target DB enforcement, discovery scan & review API, Argon2id/JWT auth & RBAC, atomic write+audit rollback, end-to-end query gateway, and SQLite/PostgreSQL parity (`test_postgres_parity.py`).
- **`tests/security/`:** SQLGlot bypass rejection (`INSERT`/`UPDATE`/`DELETE`/DDL, stacked queries, `SELECT *`, CTEs, subqueries, `UNION`), `WHERE`/`ORDER BY`/`GROUP BY` existence-inference blocking, precision/recall (`>= 90%`), zero raw PII in audit logs, and latency checks.

---

## 5. AI Usage Declaration

- **Application Runtime (Zero AI/ML):** DataShield uses **no AI models, LLMs, or external ML APIs** at runtime. Sensitive column detection (`PII_HIGH`, `FINANCIAL_CONFIDENTIAL`) and dynamic masking are 100% deterministic (regex, banking dictionaries, SQLGlot AST parsing, and rule-based policies) by design.
- **Development Assistance:** AI coding assistants (Google Antigravity / Gemini coding agent) were used during development for engineering planning, boilerplate scaffolding, refactoring, UI/UX redesign, and test authoring. All architecture, security controls, and generated code were reviewed and verified with automated tests by Team Ignite (`ZE26B12`).

---

## 6. Pre-Built Code, Open-Source Libraries & Licences

All application code in `backend/`, `frontend/`, `scripts/`, and `tests/` was written specifically for **ZENITH 2K26 (`BFSI-01`)**—no application code was copied from past projects or other teams. The synthetic **Saffron Bank** database (`data/saffron_bank.db`) is the official dataset provided by the ZENITH 2K26 hackathon.

| Library | Licence | Role in DataShield |
| :--- | :--- | :--- |
| `fastapi` / `uvicorn` | MIT / BSD-3-Clause | Backend REST API gateway & ASGI server |
| `streamlit` | Apache-2.0 | Multi-page role-filtered web interface |
| `sqlalchemy` | MIT | Dual-engine DB abstraction (SQLite & PostgreSQL) |
| `sqlglot` | MIT | Dialect-aware SQL AST parsing & lineage inspection |
| `pydantic` / `pydantic-settings` | MIT | Typed request/response schemas & `.env` configuration |
| `argon2-cffi` | MIT | Argon2id password hashing |
| `pyjwt` | MIT | Short-lived signed Bearer JWT authentication |
| `psycopg[binary]` | LGPL-3.0 | PostgreSQL database driver |
| `pandas` | BSD-3-Clause | DataFrame rendering & optional Postgres loader |
| `httpx` | BSD-3-Clause | Thin frontend HTTP client & FastAPI test transport |
| `pytest` / `ruff` | MIT | Automated testing & linting |

---

## 7. Limitations & Known Issues

1. **MVP SQL Subset:** The gateway intentionally restricts queries to single-statement `SELECT`s with explicit columns and `INNER JOIN`s (`CTEs`, subqueries, `UNION`, `LEFT/OUTER JOIN`, and `SELECT *` are rejected).
2. **Pseudonymisation vs. Anonymisation:** `HMAC_PSEUDONYM` uses keyed HMAC-SHA-256 for deterministic joinability; tokens remain linkable across queries while `HMAC_SECRET_KEY` is unchanged, and rotating the key changes future tokens.
3. **Free-Text Columns:** Unstructured text columns (e.g., `support_tickets.ticket_text`, `loan_applications.remarks`) with embedded PII patterns are flagged for Admin review and support deterministic inline regex masking (`PARTIAL_MASK` with `{"type": "text"}` for card, email, phone, PAN, and Aadhaar); unstructured person names/addresses without fixed patterns rely on column-level `REDACT`/`DENY`.
4. **Column-Level Masking vs. Row-Level Existence:** Dynamic column masking protects column values, not whether a row exists in a table (hiding row existence requires Row-Level Security or `DENY` on the table/columns).
5. **Single-Process Login Rate Limiter:** `LoginRateLimiter` stores failed attempts in process memory (`backend/app/core/security.py`), which resets on server restart and is not shared across multiple backend replicas.

---

## Documentation Index
- **Understanding & Gap Analysis:** [PROBLEM_STATEMENT.md](docs/00-project-understanding/PROBLEM_STATEMENT.md) | [PROJECT_UNDERSTANDING.md](docs/00-project-understanding/PROJECT_UNDERSTANDING.md) | [GAP_ANALYSIS.md](docs/00-project-understanding/GAP_ANALYSIS.md)
- **Requirements:** [FUNCTIONAL_REQUIREMENTS.md](docs/01-requirements/FUNCTIONAL_REQUIREMENTS.md) | [NON_FUNCTIONAL_REQUIREMENTS.md](docs/01-requirements/NON_FUNCTIONAL_REQUIREMENTS.md) | [ROLES_AND_PERMISSIONS.md](docs/01-requirements/ROLES_AND_PERMISSIONS.md) | [USE_CASES.md](docs/01-requirements/USE_CASES.md) | [TRACEABILITY_MATRIX.md](docs/01-requirements/TRACEABILITY_MATRIX.md)
- **Architecture & Security:** [SYSTEM_ARCHITECTURE.md](docs/02-architecture/SYSTEM_ARCHITECTURE.md) | [TECH_STACK.md](docs/02-architecture/TECH_STACK.md) | [DATABASE_DESIGN.md](docs/02-architecture/DATABASE_DESIGN.md) | [API_DESIGN.md](docs/02-architecture/API_DESIGN.md) | [DATA_FLOW.md](docs/02-architecture/DATA_FLOW.md) | [SECURITY_DESIGN.md](docs/02-architecture/SECURITY_DESIGN.md)
- **Roadmap & Tasks:** [DEVELOPMENT_ROADMAP.md](docs/03-planning/DEVELOPMENT_ROADMAP.md) | [TASK_BREAKDOWN.md](docs/03-planning/TASK_BREAKDOWN.md) | [TEAM_RESPONSIBILITIES.md](docs/03-planning/TEAM_RESPONSIBILITIES.md) | [MILESTONES.md](docs/03-planning/MILESTONES.md)
- **Tracking & Decisions:** [PROJECT_TRACKER.md](docs/04-tracking/PROJECT_TRACKER.md) | [IMPLEMENTATION_LOG.md](docs/04-tracking/IMPLEMENTATION_LOG.md) | [ADR-001](docs/05-decisions/ADR-001-modular-monolith-and-tech-stack.md) | [ADR-002](docs/05-decisions/ADR-002-security-edge-cases-and-scope.md)
- **Testing & Demo:** [TEST_PLAN_AND_RESULTS.md](docs/06-testing/TEST_PLAN_AND_RESULTS.md)
