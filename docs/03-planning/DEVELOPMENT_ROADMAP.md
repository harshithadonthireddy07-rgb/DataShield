# Development Roadmap — DataShield

**Last Updated:** 2026-12-18  
**Strategy:** Build a working end-to-end **Vertical Slice** first (Phases 1–7 core path on SQLite), then expand to full 9-table coverage, PostgreSQL parity, Streamlit UI, and final hardening.

## Phase Overview

| Phase | Name | Primary Objective | Key Deliverables |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Project Foundation & Setup | Establish repo skeleton, config, linting, test runner, and `/health` endpoint. | `backend/`, `frontend/`, `tests/`, `.env.example`, `.gitignore`, `requirements.txt` |
| **Phase 2** | Database Integration | Connect read-only SQLite target DB (`saffron_bank.db`) and Metadata DB via SQLAlchemy. | `target_engine.py`, `metadata_engine.py`, `metadata_models.py`, `/sources` |
| **Phase 3** | Schema Discovery & Classification | Auto-tag `PII_HIGH` and `FINANCIAL_CONFIDENTIAL` deterministically + Admin review workflow. | `schema_scanner.py`, `classifier.py`, `/scan`, `/classifications` |
| **Phase 4** | Identity, RBAC & Policy Engine | Argon2id auth, JWT, server-side roles (Admin, Support, Analyst, Auditor), deny-wins policy engine. | `security.py`, `auth.py`, `policy_engine.py`, `/policies` |
| **Phase 5** | Dynamic Masking Engine | Implement Redact, Partial Mask, Numeric Bucket/Round, HMAC-SHA-256, and edge-case handling. | `masking_engine.py`, comprehensive unit tests |
| **Phase 6** | Secure Query Gateway | SQLGlot AST validation, column lineage, `WHERE`/`ORDER BY` inference guard, read-only execution. | `sql_validator.py`, `column_lineage.py`, `query_executor.py`, `/queries/execute` |
| **Phase 7** | Audit Logging | Fail-closed audit logging for queries and admin changes; Auditor read-only endpoint. | `audit_service.py`, `/audit` |
| **Phase 8** | PostgreSQL Parity | Validate identical discovery, query, masking, and audit behaviour on PostgreSQL. | Postgres Docker/Compose config, parity integration tests |
| **Phase 9** | Streamlit Frontend Integration | Build Admin workspace, Policy Simulator, Employee Query Workbench, and Auditor Explorer. | `frontend/app.py`, `frontend/views/*`, `frontend/components/*`, `frontend/styles/*` |
| **Phase 10** | Testing, Security Validation & Demo | Full security/bypass regression suite, precision/recall metrics, Docker/CI, demo rehearsal. | `TEST_PLAN_AND_RESULTS.md`, `docker-compose.yml`, `.github/workflows/ci.yml` |
