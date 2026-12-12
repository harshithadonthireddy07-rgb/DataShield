# Functional Requirements — DataShield

**Last Updated:** 2026-12-12

| ID | Requirement | Description & Acceptance Criteria | Priority |
| :--- | :--- | :--- | :--- |
| **FR-001** | Target Data Source Management | Admin can list configured target data sources (SQLite, PostgreSQL) and test read-only connectivity via API/UI without exposing DB credentials to the frontend. | Must |
| **FR-002** | Automated Schema & Sample Discovery | Admin can trigger a scan on a target source. Scanner enumerates tables, columns, and declared types, computes a schema fingerprint, and reads bounded sample rows (never full-table scans on 100k+ row tables). | Must |
| **FR-003** | Deterministic Sensitivity Classification | Classifier applies regex, column-name dictionaries (handling abbreviations like `cust_nm`, `mob_no`, `CARD_NO` case-insensitively), and value-pattern rules to propose exact tags: `PII_HIGH`, `FINANCIAL_CONFIDENTIAL`, or `PUBLIC`/`NONE`, with evidence and confidence score. | Must |
| **FR-004** | Classification Human Review & Override | Admin can view proposed classifications, filter uncertain/low-confidence fields, and approve or override tags. Unreviewed/unclassified columns default to `DENY`. | Must |
| **FR-005** | Authentication & Server-Side Role Resolution | Users authenticate with username/password (Argon2id verified). Backend issues a short-lived signed token and resolves user identity and assigned roles from server-side metadata on every request. | Must |
| **FR-006** | Role-Based Masking Policy Management | Admin can create, update, enable/disable, and prioritize masking policies per role and per tag or specific column. | Must |
| **FR-007** | Deterministic Policy Evaluation | Policy engine resolves effective action per output column using precedence: column-specific > tag-wide; deny-wins at equal specificity; deny-wins across multiple roles; unreviewed/missing policy -> `DENY`. | Must |
| **FR-008** | Dynamic Data Masking Functions | Masking engine transforms values in-memory before API serialization: `ALLOW`, `REDACT` (`REDACTED`), `PARTIAL_MASK` (phone, card, email), `NUMERIC_BUCKET` (range bucketing), `NUMERIC_ROUND` (rounding), `HMAC_PSEUDONYM` (keyed HMAC-SHA-256), and `DENY`. | Must |
| **FR-009** | Secure Query Gateway & SQL Validation | Backend parses submitted queries with SQLGlot, enforces `SELECT`-only, rejects writes/DDL/multiple statements/`SELECT *`/CTEs/subqueries/ambiguous columns, and rejects queries referencing `DENY` or `REDACT` columns in `WHERE`, `ORDER BY`, `GROUP BY`, `HAVING`, or `JOIN ON`. | Must |
| **FR-010** | Read-Only Execution & Source Integrity | Validated queries execute with bound parameters through a read-only target DB connection. Original source tables remain 100% unmodified. | Must |
| **FR-011** | Multi-Backend Parity | All discovery, validation, execution, and masking workflows operate identically on both **SQLite** and **PostgreSQL**. | Must |
| **FR-012** | Fail-Closed Audit Logging | Every query execution (allowed, masked, denied) and admin classification/policy change writes an audit event (actor, role, timestamp, source, query fingerprint, referenced columns, decision, masking actions, row count, duration) without raw PII. If audit write fails, protected data is not returned. | Must |
| **FR-013** | Policy Simulator | Admin can preview the same synthetic record under different roles (e.g., Support vs Analyst) with decision rationale before/after policy activation. | Should |
| **FR-014** | Employee Query Workbench | Employees select from pre-approved query templates or a constrained query builder in Streamlit; results display only backend-masked output alongside a role switcher/indicator for demo clarity. | Must |
| **FR-015** | Auditor Read-Only Audit Explorer | Authenticated Auditor (and Admin) can search and filter audit events by actor, role, decision, and time range without gaining access to raw PII. | Must |
