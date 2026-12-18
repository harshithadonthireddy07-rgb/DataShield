# Test Strategy, Validation Metrics & Demo Plan — DataShield

**Last Updated:** 2026-12-18

## 1. Testing Strategy

| Test Layer | Location | What It Verifies |
| :--- | :--- | :--- |
| **Unit Tests** | `tests/unit/` | Classifier rules, policy precedence, multi-role deny-wins, unreviewed default-deny, all masking functions (`REDACT`, `PARTIAL_MASK`, `NUMERIC_BUCKET`, `NUMERIC_ROUND`, `HMAC_PSEUDONYM`), NULL/edge cases. |
| **SQL Security Tests** | `tests/security/` | Rejection of `INSERT`/`UPDATE`/`DELETE`/DDL, stacked queries, `SELECT *`, CTEs/subqueries, `UNION`, non-`INNER` joins, alias obfuscation, and `WHERE`/`ORDER BY`/`GROUP BY`/`HAVING`/`JOIN ON` inference attempts on any `DENY` or `MASK` column. |
| **API & Auth Tests** | `tests/integration/` | Argon2id login, expired/invalid JWT rejection (`401`), client-supplied role spoofing ignored, admin-only route protection (`403`), fail-closed audit behaviour. |
| **Data Integrity Tests** | `tests/security/` | Row count and content checksums of target Saffron Bank tables before and after discovery/query runs (must be 0 changes). |
| **Backend Parity Tests** | `tests/integration/` | Identical query/masking/audit test suite executed against both **SQLite** and **PostgreSQL**. |

## 2. Test Case Registry (`TC-*`)

| Test ID | Related Req | Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **TC-001** | FR-001 | Connect & test read-only SQLite target | Returns `200 OK`; write attempt fails | PASS (temp SQLite DB, 2026-12-12) |
| **TC-002** | FR-002, NFR-002 | Run bounded scan on 9 tables (~129k rows) | Completes < 5s; schema fingerprint saved | PASS (`data/saffron_bank.db`, 2026-12-13) |
| **TC-003** | FR-003 | Classify labelled reference columns | >= 90% precision & recall on `PII_HIGH` / `FINANCIAL_CONFIDENTIAL` | PASS (core reference fields, 2026-12-13) |
| **TC-004** | FR-004, SEC-003 | Query unreviewed column before Admin approval | Rejected with `403` (`DENY` default) | PASS (2026-12-17) |
| **TC-005** | FR-005, SEC-006 | Login, verify JWT, send forged `role: admin` header | Forged role ignored; server-side role enforced | PASS (2026-12-13) |
| **TC-006** | FR-006 | Non-admin attempts `POST /api/v1/policies` | Rejected with `403 Forbidden` | PASS (2026-12-13) |
| **TC-007** | FR-007, SEC-005 | Multi-role user (`support` + `analyst`) queries field | Deny-wins (most restrictive action applied) | PASS (2026-12-13) |
| **TC-008** | FR-008 | Phone/card/email partial mask + `NULL`/short values | Exact masked format; no crashes on edge cases | PASS (masking unit tests, 2026-12-16) |
| **TC-009** | FR-008 | Numeric `FINANCIAL_CONFIDENTIAL` bucket & round | Values mapped to configured bucket/rounded value | PASS (masking unit tests, 2026-12-16) |
| **TC-010** | FR-009 | Submit `UPDATE`, `; DROP TABLE`, or `SELECT *` | Rejected with `400 Bad Request` | PASS (validator unit/security, 2026-12-14) |
| **TC-011** | FR-009, SEC-004 | `WHERE mob_no = '...'` or `ORDER BY balance` when `DENY` or `MASK` | Rejected with `403 Forbidden` (inference blocked) | PASS (lineage/policy security, 2026-12-18) |
| **TC-012** | FR-010, SEC-002 | Compare target DB checksums before & after 50 queries | 0 rows added, updated, or deleted | PASS (E2E checksums, 2026-12-17) |
| **TC-013** | FR-012, SEC-003, SEC-008 | Execute allowed/denied queries + simulate audit failure | Audit rows present with 0 raw PII; failure aborts response | PASS (admin audit & fail-closed, 2026-12-14) |
| **TC-014** | FR-011, NFR-004 | Run core suite on SQLite and PostgreSQL | Identical masked outputs and audit records | PASS (8/8 passed incl. live PostgreSQL, 2026-12-17) |
| **TC-015..017** | FR-013..015 | UI acceptance: Simulator, Workbench role switch, Auditor Explorer | End-to-end flows work without manual DB edits | PASS (API E2E verified; UI flows ready, 2026-12-17) |
| **TC-018..019** | SEC-008, NFR-001 | Negative PII leak scan in logs + latency benchmark | 0 raw PII in logs; E2E TestClient budget < 500 ms (gateway overhead < 150 ms) | PASS (86/86 suite pass; 0 PII in audit; <500ms E2E TestClient budget, 2026-12-18) |

## 3. Judge-Facing Demo Workflow
1. **Connect & Discover:** Show Saffron Bank SQLite DB connected read-only; run schema scanner across all 9 tables.
2. **Explain & Review:** Show `PII_HIGH` and `FINANCIAL_CONFIDENTIAL` tags with evidence (including abbreviated columns); approve/override as Admin.
3. **Configure & Simulate:** Show Support vs Analyst policies (partial mask, numeric bucketing/rounding, HMAC) in Policy Simulator.
4. **Role Switcher Live Query:** Run the same template query in Query Workbench as **Support** and **Analyst**, comparing masked outputs.
5. **Security & Inference Block:** Attempt a query requesting a `DENY` column or filtering on a `REDACT` column -> show safe rejection.
6. **Audit & Integrity:** Switch to **Auditor** in Audit Explorer (show allowed/denied events with zero raw PII), then verify source DB checksums are unchanged.
7. **PostgreSQL Parity:** Switch target source to PostgreSQL and repeat core query.

## 4. Judge Questions to Prepare For
- *Why mask in FastAPI instead of Streamlit?* Backend is the security boundary; UI must never receive raw unauthorized data.
- *Why SQLGlot if it's not a security boundary?* It gives us dialect-aware ASTs so our validator and lineage resolver can enforce allowlists and block inference.
- *Is HMAC-SHA-256 anonymisation?* No, it is keyed pseudonymisation (linkable while the key is constant); we document this honestly.
- *How do you prevent inference via `WHERE` or `ORDER BY`?* Queries referencing any `DENY` or `MASK` column in filter/sort/group/join clauses are rejected before execution.
