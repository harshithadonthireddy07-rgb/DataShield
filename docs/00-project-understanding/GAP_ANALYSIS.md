# Gap Analysis — Official Brief vs. Proposed Architecture

**Last Updated:** 2026-12-12

## 1. Mandatory Official Requirements Coverage

| Official Requirement | Proposed Solution Coverage | Status / Gap |
| :--- | :--- | :--- |
| Auto-tag `PII_HIGH` & `FINANCIAL_CONFIDENTIAL` from schema + sample rows | `schema_scanner.py` + `classifier.py` using deterministic regex/dictionaries + bounded samples | **Covered** (Must verify exact column patterns once Saffron Bank SQLite DB is placed in `data/`) |
| No AI/ML required (regex & rules by design) | Strictly deterministic rules; zero ML/NER dependencies | **Covered** |
| Role-based dynamic masking (Redaction, Partial Masking, Hashing) | `masking_engine.py` (Redact, Phone/Card partial, Range Bucket/Round, HMAC-SHA-256) | **Covered** (Added numeric bucketing & rounding per user decision) |
| Underlying raw tables remain intact & unmodified | Read-only target DB account, `SELECT`-only gateway, separate metadata DB, integrity tests | **Covered** |
| Operate cleanly on at least 2 DB backends | SQLAlchemy abstraction targeting SQLite first, PostgreSQL second | **Covered** |
| Complete audit trail of access & masking activity | `audit_service.py` with fail-closed logging, zero raw PII in logs | **Covered** |
| Demo interface (CLI, Postman, or Streamlit with role switcher) | FastAPI OpenAPI/Postman-ready + Streamlit Admin & Employee UI | **Covered** |

## 2. Critical Gaps & Security Risks Identified and Resolved

1. **Side-Channel Inference via `WHERE` / `ORDER BY` / `GROUP BY`:**
   - *Gap in initial PDF:* Initial design focused masking/denial on output `SELECT` projections, leaving `WHERE phone = '...'` or `ORDER BY balance DESC` as an inference vector.
   - *Resolution:* `sql_validator.py` and `column_lineage.py` will inspect all clauses (`WHERE`, `ORDER BY`, `GROUP BY`, `HAVING`, `JOIN ON`) and **reject** queries referencing any column whose effective policy for the user is `DENY` or `REDACT`.
2. **Unclassified / Unreviewed Columns:**
   - *Gap in initial PDF:* Needed explicit default for newly discovered or unreviewed columns.
   - *Resolution:* Fail-closed **`DENY` by default** until an Admin reviews and approves the classification.
3. **Multi-Role Policy Conflicts:**
   - *Gap in initial PDF:* `user_roles` supports multiple roles per user, but precedence only addressed column-vs-tag for a single role.
   - *Resolution:* **Deny-wins (most restrictive)** across all assigned roles.
4. **Numeric `FINANCIAL_CONFIDENTIAL` Masking:**
   - *Gap in initial PDF:* Only string partial masks (phone, card) and HMAC were specified.
   - *Resolution:* Added configurable **range bucketing** (e.g., `10k-50k`) and **rounding** (e.g., nearest `1000`), alongside full redaction.
5. **Unverified Dataset Schema:**
   - *Remaining Gap:* Exact table names, column names, and foreign keys of the 9 Saffron Bank tables cannot be verified until the dataset ZIP is placed locally in `data/`. Schema-specific rules and templates will be finalized in Phase 2 once `data/saffron_bank.db` is available.

## 3. MVP Scope vs. Post-MVP Enhancements

| Feature | MVP (Hackathon Core) | Post-MVP / Optional |
| :--- | :--- | :--- |
| **Target Backends** | SQLite + PostgreSQL | MySQL parity |
| **Query Input Mode** | Pre-approved templates + constrained query builder | Validated free-form `SELECT` SQL, `SELECT *` expansion, CTEs/subqueries |
| **Roles** | Admin, Support, Analyst, Auditor (basic read-only audit) | Custom role creation UI, SSO/OAuth2 |
| **Masking Methods** | Redact, Partial (Phone/Card/Email), Range Bucket, Rounding, HMAC-SHA-256, Deny | Format-preserving encryption (FPE), differential privacy |
| **Classification** | Deterministic regex + dictionaries + human review | Optional NER model fallback for free-text columns |
| **Deployment** | Local Python venv + SQLite; Docker Compose for Postgres | Cloud-hosted HTTPS deployment + full CI/CD release pipeline |
