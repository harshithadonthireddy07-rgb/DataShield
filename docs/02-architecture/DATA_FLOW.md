# Data Flow — DataShield

**Last Updated:** 2026-12-18

## 1. Discovery & Policy Configuration Flow (Admin)
1. Admin authenticates (`POST /api/v1/auth/login`) and selects a preconfigured target source.
2. `schema_scanner.py` connects using a **read-only** SQLAlchemy engine, inspects table/column metadata, computes a schema fingerprint, and fetches **bounded samples** (e.g., `LIMIT 25` per table).
3. `classifier.py` evaluates column names, declared types, and sample values using deterministic regex/dictionaries to propose `PII_HIGH`, `FINANCIAL_CONFIDENTIAL`, or `PUBLIC` with evidence and confidence.
4. Findings are saved in `column_classifications` (`review_status = PENDING`) scoped to that `scan_run_id` so historical snapshots remain independent. Until approved, columns default to `DENY`.
5. Admin reviews/overrides tags (`PATCH /api/v1/classifications/{id}`) or atomically bulk-approves (`POST /api/v1/scans/{id}/bulk-approve`), configures policies (`POST /api/v1/policies`), and tests them in the **Policy Simulator**. All admin mutations (`scan`, `bulk-approve`, `classification review`, `policy upsert`) share an atomic DB transaction with fail-closed audit logging (`ADMIN_DISCOVERY_SCAN`, `ADMIN_CLASSIFICATION_CHANGE`, `ADMIN_POLICY_CHANGE`), and simulations log `ADMIN_POLICY_SIMULATION`.

## 2. Secure Query Execution Flow (Employee)

```mermaid
sequenceDiagram
    participant U as Employee (Streamlit)
    participant API as FastAPI Gateway
    participant Auth as Auth & RBAC
    participant SQL as SQLGlot Validator & Lineage
    participant Pol as Policy Engine
    participant DB as Target DB (Read-Only)
    participant Mask as Masking Engine
    participant Aud as Audit Service (Fail-Closed)

    U->>API: POST /api/v1/queries/execute (JWT + template/builder query + params)
    API->>Auth: Verify JWT & resolve server-side roles
    Auth-->>API: User + Roles (e.g., [support])
    API->>SQL: Parse AST, enforce SELECT-only, resolve column lineage
    SQL->>Pol: Check policies for output & WHERE/ORDER BY/GROUP BY/HAVING/JOIN ON columns
    alt Any DENY output OR any DENY/MASK in WHERE/ORDER BY/GROUP BY/HAVING/JOIN ON
        Pol-->>API: Reject (403 Forbidden)
        API->>Aud: Write DENIED audit event (no raw PII)
        API-->>U: Safe denial error
    else Permitted (ALLOW / MASK)
        Pol-->>API: Effective masking action per output column
        API->>DB: Execute parameterized SELECT (read-only + row limit + DB timeout)
        DB-->>API: Raw rows (inside backend memory only)
        API->>Mask: Apply Redact / Partial / Bucket / Round / HMAC-SHA-256
        Mask-->>API: Masked rows
        API->>Aud: Write ALLOWED/MASKED audit event (fail-closed)
        Aud-->>API: Audit ID
        API-->>U: Return masked JSON rows + audit_id
    end
```
