# System Architecture (HLD & LLD) — DataShield

**Last Updated:** 2026-12-18

## 1. High-Level Design (HLD)
DataShield is structured as a **Modular Monolith** (FastAPI backend + Streamlit frontend) to balance strict security boundaries with hackathon build speed and debuggability.

```mermaid
flowchart TB
    User["Admin / Support / Analyst / Auditor"] --> UI["Streamlit Frontend (Presentation Layer)"]
    UI -->|"HTTPS / JSON (JWT)"| API["FastAPI Backend (Security & Gateway Boundary)"]

    subgraph Backend["FastAPI Modular Monolith"]
        Auth["Auth & RBAC Resolution"]
        Scan["Schema Scanner & Classifier"]
        Policy["Policy Engine"]
        Gateway["SQLGlot Validator & Lineage"]
        Mask["Masking Engine"]
        Audit["Fail-Closed Audit Service"]
    end

    API --> Backend
    Backend -->|"Read-Only SQLAlchemy"| TargetDB[("Target Bank DB\n(SQLite / PostgreSQL)")]
    Backend -->|"Read/Write SQLAlchemy"| MetaDB[("Metadata DB\n(Users, Policies, Scans, Audits)")]
```

## 2. Layered Responsibilities & Boundaries

| Layer | Technology | Responsibility | Strict Boundary |
| :--- | :--- | :--- | :--- |
| **Presentation** | Streamlit | Render Admin/Employee/Auditor pages, call FastAPI, display safe output. | **Never** connects to Target DB; **never** enforces security alone. |
| **API** | FastAPI Routers | Authenticate requests, resolve server-side roles, validate Pydantic schemas, call services. | **Never** trusts client-supplied role values; no business logic in routes. |
| **Application Services** | Python Services | Orchestrate scanning, SQL validation, lineage, policy evaluation, masking, and auditing. | Independent of Streamlit; unit-testable. |
| **Domain Logic** | Pure Python | Classification rules, policy precedence, masking functions, SQL AST checks. | Zero framework/UI coupling. |
| **Persistence** | SQLAlchemy 2.x | Separate engines for Target DB (read-only) and Metadata DB. | Never stores masked copies in Target DB or mutates bank tables. |

## 3. Low-Level Design (LLD): Modular Repository Structure
```text
DataShield/
├── backend/
│   └── app/
│       ├── main.py                  # FastAPI entrypoint, CORS, health, router mounting
│       ├── core/
│       │   ├── config.py            # Pydantic settings (env vars, secrets)
│       │   ├── logging.py           # Structured logging (zero PII)
│       │   └── security.py          # Argon2id hashing, JWT creation/verification, rate limits
│       ├── api/v1/
│       │   ├── auth.py              # /login, /me
│       │   ├── sources.py           # /sources, /test, /scan
│       │   ├── discovery.py         # /scans, /scans/{id}, /compare, /bulk-approve
│       │   ├── classifications.py   # /classifications/{id}
│       │   ├── policies.py          # /policies, /simulate
│       │   ├── queries.py           # /queries/execute, /queries/templates
│       │   └── audit.py             # /audit
│       ├── db/
│       │   ├── target_engine.py     # Read-only SQLAlchemy engine factory (SQLite/Postgres)
│       │   ├── metadata_engine.py   # Metadata DB engine & session lifecycle
│       │   ├── metadata_models.py   # ORM models for DataShield metadata
│       │   └── repositories/        # CRUD helpers for metadata entities
│       ├── schemas/                 # Pydantic request/response contracts
│       └── services/
│           ├── schema_scanner.py    # Metadata + bounded sampling + schema fingerprint
│           ├── classifier.py        # Deterministic regex/dictionary rules
│           ├── policy_engine.py     # Precedence & deny-wins resolver
│           ├── sql_validator.py     # SQLGlot AST allowlist & inference guard
│           ├── column_lineage.py    # Output/clause column -> source column mapping
│           ├── query_executor.py    # Parameterized read-only execution + limits
│           ├── masking_engine.py    # Redact, partial, bucket, round, HMAC-SHA-256
│           └── audit_service.py     # Fail-closed audit writer & query reader
├── frontend/
│   ├── app.py                       # Login, session state, role-aware st.navigation
│   ├── assets/                      # Enterprise branding assets (datashield_logo.png)
│   ├── views/                       # 1_Admin_Dashboard..7_Audit_Explorer
│   ├── components/                  # api_client, auth_guard, schema_catalog, ui
│   └── styles/                      # Enterprise banking theme (theme.py)
├── .streamlit/config.toml           # Streamlit theme configuration
├── data/                            # Local synthetic dataset (GITIGNORED)
├── tests/
│   ├── unit/
│   ├── integration/
│   └── security/
├── scripts/                         # Seed demo users/policies, schema inspection, PG loader
├── docs/                            # Project documentation & tracking
├── .github/workflows/ci.yml         # GitHub Actions CI (ruff + pytest)
├── Dockerfile.backend
├── Dockerfile.frontend
├── docker-compose.yml
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
└── README.md
```
