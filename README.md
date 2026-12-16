# DataShield — Smart Data Masking System for PII Protection

**ZENITH 2K26 | Problem Statement `BFSI-01` | Team Ignite (`T-0123`)**

DataShield is a role-aware dynamic data masking gateway for banking databases. It automatically discovers and tags sensitive columns (`PII_HIGH` and `FINANCIAL_CONFIDENTIAL`) using deterministic rules, and dynamically masks, pseudonymises, or denies query results based on the authenticated user's server-resolved role—without ever modifying the underlying source database.

## Key Capabilities
- **Dual-Backend Support:** Verified end-to-end on both **SQLite** and **PostgreSQL** (`PRAGMA query_only = ON` / `READ ONLY` session mode).
- **Deterministic Discovery (`No AI/ML`):** Bounded schema scanner (`LIMIT 25` per table) + regex/dictionary classifier with Admin human-review workflow.
- **Deny-Wins RBAC & Policy Engine:** Argon2id + JWT auth, server-side role resolution, `COLUMN > TAG` precedence, multi-role deny-wins, and `DENY` by default for unreviewed columns.
- **SQLGlot Gateway & Inference Guard:** `SELECT`-only allowlist, alias/join lineage resolution, and rejection of `WHERE`/`ORDER BY`/`GROUP BY`/`HAVING`/`JOIN ON` on `DENY`/`REDACT` columns.
- **Dynamic Masking:** `ALLOW`, `REDACT`, `PARTIAL_MASK` (phone, card, email), `HMAC_PSEUDONYM` (HMAC-SHA-256), `NUMERIC_BUCKET`, and `NUMERIC_ROUND`.
- **Fail-Closed Audit Trail & Role-Filtered UI:** Zero raw PII in audit logs; Streamlit thin client with role-filtered navigation (`st.navigation`).

## Quickstart (Local)

1. **Create virtual environment & install dependencies:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   ```
2. **Configure environment:**
   Copy `.env.example` to `.env` and set strong random values for `JWT_SECRET_KEY` and `HMAC_SECRET_KEY`. Place `saffron_bank.db` in `data/saffron_bank.db` (gitignored).
3. **Seed demo accounts & baseline policies:**
   ```powershell
   .\.venv\Scripts\python.exe -m scripts.seed_demo
   ```
   | Role | Username | Password |
   | :--- | :--- | :--- |
   | Admin | `admin_demo` | `Admin@123` |
   | Support | `support_demo` | `Support@123` |
   | Analyst | `analyst_demo` | `Analyst@123` |
   | Auditor | `auditor_demo` | `Auditor@123` |
4. **Run Backend & Frontend:**
   ```powershell
   # Terminal 1 (FastAPI)
   .\.venv\Scripts\uvicorn.exe backend.app.main:app --reload

   # Terminal 2 (Streamlit)
   .\.venv\Scripts\streamlit.exe run frontend/app.py
   ```
5. **Run Linter & Tests:**
   ```powershell
   .\.venv\Scripts\python.exe -m ruff check .
   .\.venv\Scripts\python.exe -m pytest -v
   ```

## Known Limitations
- **MVP SQL Subset:** `SELECT`-only with explicit columns and `INNER JOIN`s; CTEs, subqueries, `UNION`, and `SELECT *` are intentionally rejected.
- **Keyed HMAC Pseudonymisation:** Provides deterministic linkable pseudonyms (not irreversible anonymisation); rotating `HMAC_SECRET_KEY` changes tokens.
- **Free-Text Columns:** Embedded PII inside unstructured notes/remarks is flagged for human review rather than redacting substrings inside free text.

## Documentation Index
- **Understanding & Gap Analysis:** [PROBLEM_STATEMENT.md](docs/00-project-understanding/PROBLEM_STATEMENT.md) | [PROJECT_UNDERSTANDING.md](docs/00-project-understanding/PROJECT_UNDERSTANDING.md) | [GAP_ANALYSIS.md](docs/00-project-understanding/GAP_ANALYSIS.md)
- **Requirements:** [FUNCTIONAL_REQUIREMENTS.md](docs/01-requirements/FUNCTIONAL_REQUIREMENTS.md) | [NON_FUNCTIONAL_REQUIREMENTS.md](docs/01-requirements/NON_FUNCTIONAL_REQUIREMENTS.md) | [ROLES_AND_PERMISSIONS.md](docs/01-requirements/ROLES_AND_PERMISSIONS.md) | [USE_CASES.md](docs/01-requirements/USE_CASES.md) | [TRACEABILITY_MATRIX.md](docs/01-requirements/TRACEABILITY_MATRIX.md)
- **Architecture & Security:** [SYSTEM_ARCHITECTURE.md](docs/02-architecture/SYSTEM_ARCHITECTURE.md) | [TECH_STACK.md](docs/02-architecture/TECH_STACK.md) | [DATABASE_DESIGN.md](docs/02-architecture/DATABASE_DESIGN.md) | [API_DESIGN.md](docs/02-architecture/API_DESIGN.md) | [DATA_FLOW.md](docs/02-architecture/DATA_FLOW.md) | [SECURITY_DESIGN.md](docs/02-architecture/SECURITY_DESIGN.md)
- **Roadmap & Tasks:** [DEVELOPMENT_ROADMAP.md](docs/03-planning/DEVELOPMENT_ROADMAP.md) | [TASK_BREAKDOWN.md](docs/03-planning/TASK_BREAKDOWN.md) | [TEAM_RESPONSIBILITIES.md](docs/03-planning/TEAM_RESPONSIBILITIES.md) | [MILESTONES.md](docs/03-planning/MILESTONES.md) | [DEPENDENCIES.md](docs/03-planning/DEPENDENCIES.md)
- **Tracking & Decisions:** [PROJECT_TRACKER.md](docs/04-tracking/PROJECT_TRACKER.md) | [IMPLEMENTATION_LOG.md](docs/04-tracking/IMPLEMENTATION_LOG.md) | [ADR-001](docs/05-decisions/ADR-001-modular-monolith-and-tech-stack.md) | [ADR-002](docs/05-decisions/ADR-002-security-edge-cases-and-scope.md)
- **Testing & Demo:** [TEST_PLAN_AND_RESULTS.md](docs/06-testing/TEST_PLAN_AND_RESULTS.md)
