# Team Responsibilities by Functional Area — DataShield

**Last Updated:** 2026-12-18  
**Note:** Specific teammate names are intentionally left `UNASSIGNED` until contributor availability is finalized. Every task in `TASK_BREAKDOWN.md` maps to one of these 7 functional areas.

| Functional Area | Owned Modules / Directories | Primary Responsibilities | Key Interfaces / Handoff Contracts |
| :--- | :--- | :--- | :--- |
| **Backend Development** | `backend/app/main.py`, `api/v1/*`, `schemas/*`, `services/classifier.py`, `services/masking_engine.py`, `services/query_executor.py` | FastAPI routers, Pydantic schemas, deterministic classifier, masking transforms, query templates & execution. | Exposes `/api/v1/*` OpenAPI contract to Frontend; calls Security & DB layers. |
| **Frontend / Streamlit Development** | `frontend/app.py`, `frontend/views/*`, `frontend/components/*`, `frontend/styles/*` | Admin dashboard, discovery review, policy editor/simulator, Employee Query Workbench, Auditor Explorer. | Consumes FastAPI JSON endpoints only; **never** imports `sqlalchemy` or accesses `data/`. |
| **Database Integration** | `backend/app/db/*`, `services/schema_scanner.py`, `scripts/` | Read-only Target DB engine (SQLite & PostgreSQL), Metadata DB models, bounded schema scanner, parity setup. | Provides SQLAlchemy engines/sessions & schema metadata to Backend & Security. |
| **Security & Access Control** | `core/security.py`, `services/policy_engine.py`, `services/sql_validator.py`, `services/column_lineage.py`, `services/audit_service.py` | Argon2id/JWT auth, server-side RBAC, deny-wins policy engine, SQLGlot AST & inference guard, fail-closed audit. | Enforces security boundaries before `query_executor.py` runs any SQL. |
| **Testing & Validation** | `tests/unit/`, `tests/integration/`, `tests/security/`, `docs/06-testing/` | Unit tests, SQL bypass/inference tests, source-integrity checksums, SQLite/Postgres parity, precision/recall metrics. | Verifies every `FR-*`, `SEC-*`, and `NFR-*` before tasks are marked `COMPLETED`. |
| **DevOps / Deployment** | `.gitignore`, `.env.example`, `requirements.txt`, `Dockerfile.*`, `docker-compose.yml`, `.github/workflows/ci.yml` | Local `.venv` reproducibility, Docker Compose for Postgres/app, GitHub Actions CI (`ruff` + `pytest`). | Ensures clean setup and reliable local/containerized demo fallback. |
| **Documentation** | `README.md`, `docs/*` | Requirements, architecture, tracker, implementation logs, status reports, ADRs, demo script. | Maintains repository as single source of truth across all phases. |
