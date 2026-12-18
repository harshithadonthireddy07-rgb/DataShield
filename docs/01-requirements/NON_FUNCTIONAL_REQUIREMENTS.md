# Non-Functional & Security Requirements — DataShield

**Last Updated:** 2026-12-18

## 1. Security Requirements (`SEC-*`)

| ID | Requirement | Target / Verification Criteria |
| :--- | :--- | :--- |
| **SEC-001** | Backend-Enforced Security Boundary | Streamlit never connects directly to the target DB and never receives unmasked data for denied/masked columns. |
| **SEC-002** | Zero Source Data Mutation | Target DB uses a read-only account/mode; SQL validator blocks all DML/DDL; before/after row checksums match 100%. |
| **SEC-003** | Fail-Closed Defaults | Unclassified/unreviewed columns default to `DENY`. Missing policies default to `DENY`. Failed audit writes abort the query response. |
| **SEC-004** | Inference Attack Prevention | Queries referencing any `DENY` or `MASK` column in `WHERE`, `ORDER BY`, `GROUP BY`, `HAVING`, or `JOIN ON` are rejected before execution. |
| **SEC-005** | Multi-Role Deny-Wins | When a user has multiple roles, the most restrictive action (`DENY > REDACT > MASK/BUCKET/ROUND/HMAC > ALLOW`) always applies. |
| **SEC-006** | Password & Token Hygiene | Passwords hashed with Argon2id; no plaintext passwords stored. Short-lived signed JWTs; login rate-limited; generic auth error messages. |
| **SEC-007** | Cryptographic & Secret Hygiene | HMAC-SHA-256 uses a server-side secret key (never unsalted SHA-256). DB credentials, JWT keys, and HMAC keys are loaded from environment/secrets, never committed to Git or sent to frontend. |
| **SEC-008** | Zero Raw PII in Logs & Errors | Audit logs, application logs, and HTTP error responses must never contain raw PII, card/phone values, passwords, or secrets. |

## 2. Non-Functional Requirements (`NFR-*`)

| ID | Category | Requirement | Target |
| :--- | :--- | :--- | :--- |
| **NFR-001** | Performance | Query gateway overhead (parse + validate + policy + mask + audit) over baseline DB query. | < 150 ms overhead for standard template queries (up to `MAX_QUERY_ROWS = 500` rows). |
| **NFR-002** | Performance | Schema discovery scan time on 9 tables (~129k rows total). | < 5 seconds using bounded sampling (`LIMIT` per table, no full-table scans). |
| **NFR-003** | Scalability | Enforce maximum returned row limit (`MAX_QUERY_ROWS = 500`) and DB query timeout (`QUERY_TIMEOUT_SECONDS = 10`) per request. | Prevents memory exhaustion on 100k-row `transactions` table. |
| **NFR-004** | Reliability | Dual-backend behavioural parity across SQLite and PostgreSQL. | 100% pass rate on shared integration test suite for both backends. |
| **NFR-005** | Maintainability | Clean modular monolith with separated routers, services, domain logic, and persistence layers. | Unit tests cover core domain services without requiring Streamlit or live DB. |
| **NFR-006** | Usability | Clear role-switching demo experience and safe, understandable error messages when a query is denied. | Evaluator can complete end-to-end demo without manual DB edits. |
| **NFR-007** | Privacy | Keyed HMAC pseudonymisation preserves join/grouping utility for Analysts without exposing raw identifiers. | Deterministic within key lifecycle; documented as pseudonymisation (linkable), not anonymisation. |
