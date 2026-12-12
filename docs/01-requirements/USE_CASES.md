# Use Cases — DataShield

**Last Updated:** 2026-12-12

## UC-001: Discover and Classify Sensitive Columns
- **Actor:** Administrator
- **Preconditions:** Admin is authenticated; target SQLite/PostgreSQL source is configured.
- **Flow:**
  1. Admin selects target source and clicks **Test Connection** (`POST /api/v1/sources/{id}/test`).
  2. Admin triggers **Run Discovery Scan** (`POST /api/v1/sources/{id}/scan`).
  3. System inspects schema metadata and bounded sample rows, applying deterministic rules to propose `PII_HIGH` and `FINANCIAL_CONFIDENTIAL` tags with evidence and confidence.
  4. Admin opens **Discovery Review**, inspects uncertain/abbreviated fields (e.g., `mob_no`, `CARD_NO`), and approves or overrides tags (`PATCH /api/v1/classifications/{id}`).
- **Postconditions:** Approved classifications are persisted in metadata DB and audited; unreviewed columns remain `DENY` by default.

## UC-002: Configure & Simulate Role-Based Masking Policies
- **Actor:** Administrator
- **Preconditions:** Classifications are reviewed.
- **Flow:**
  1. Admin opens **Role Policies** and configures actions (e.g., `support` -> `PII_HIGH` -> `PARTIAL_MASK`; `analyst` -> `FINANCIAL_CONFIDENTIAL` numeric -> `NUMERIC_BUCKET`).
  2. Admin opens **Policy Simulator**, selects a sample record, and compares outputs across `support` and `analyst` roles.
  3. Admin saves/activates policies (`POST /api/v1/policies`).
- **Postconditions:** Policies are active and policy changes are recorded in the audit log.

## UC-003: Execute Role-Masked Query via Workbench
- **Actor:** Support Employee or Analyst
- **Preconditions:** User is authenticated; backend resolves their role(s) server-side.
- **Flow:**
  1. Employee opens **Query Workbench** and selects a pre-approved template or builds a constrained query.
  2. Frontend sends query request to `POST /api/v1/queries/execute`.
  3. Backend validates SQL via SQLGlot, resolves column lineage, checks `WHERE`/`ORDER BY`/`GROUP BY` for restricted columns, evaluates policies, executes read-only SQL with bound parameters, masks results in-memory, and writes a fail-closed audit event.
  4. Employee views masked results in Streamlit.
- **Alternative Flow (Denied / Inference Attempt):** If the query requests a `DENY` column or filters/sorts on a `DENY`/`REDACT` column, backend rejects the entire query with a safe error and logs the denial.

## UC-004: Inspect Audit Trail
- **Actor:** Auditor or Administrator
- **Preconditions:** User has `auditor` or `admin` role.
- **Flow:**
  1. User opens **Audit Explorer** (`GET /api/v1/audit`).
  2. User filters events by actor, role, decision (`ALLOWED`, `MASKED`, `DENIED`), or date range.
  3. System displays metadata (query fingerprint, columns, masking actions, row count) with zero raw PII.
