# Security Design & Threat Model — DataShield

**Last Updated:** 2026-12-18

## 1. Core Security Principles
1. **Backend as the Single Security Boundary:** Streamlit is an untrusted presentation client; it never holds DB credentials or raw unmasked data for restricted columns.
2. **Fail-Closed Everywhere:**
   - Unclassified / unreviewed columns -> `DENY`.
   - Missing policy -> `DENY`.
   - Multi-role conflict -> **deny-wins** (most restrictive).
   - Audit write failure -> abort response, do not return protected data.
3. **Zero Source Mutation:** Target DB uses a read-only user/mode; SQL validator blocks all writes/DDL; integrity tests verify zero row changes.

## 2. Threat Model & Mitigations

| Threat | Attack Vector | Mitigation in DataShield |
| :--- | :--- | :--- |
| **Role Spoofing** | Client sends `role: admin` in request body/UI state. | Ignore client role claims; resolve roles from server-side `user_roles` table on every request. |
| **SQL Injection / Write Attack** | Malicious SQL (`; DROP TABLE`, `UPDATE`, `UNION SELECT`). | Pre-approved templates/constrained builder (`ALLOW_RAW_SQL=false` rejects raw SQL) + SQLGlot AST `SELECT`-only + single-statement enforcement + bound parameters + read-only DB account + DB query timeouts (`sqlite_query_deadline` / PG `statement_timeout`). |
| **Side-Channel Inference** | `WHERE mob_no = '9876543210'` or `ORDER BY balance DESC` on masked/denied fields. | `sql_validator.py` + `column_lineage.py` reject any query using any `DENY` or `MASK` column (`blocks_inference_clauses`) in `WHERE`, `ORDER BY`, `GROUP BY`, `HAVING`, or `JOIN ON`. |
| **Alias / Join Obfuscation** | `SELECT c.mob_no AS x FROM customers c` to evade column-name checks. | `column_lineage.py` resolves every alias and joined column back to its physical `(table, column)` before policy evaluation; ambiguous lineage is rejected. |
| **Raw PII Leakage in Logs** | Logging raw SQL literals, error stack traces, or result rows. | Audit logs store only query fingerprints, column names, and masking actions; errors return safe generic messages. |
| **Weak Pseudonymisation** | Using plain unsalted SHA-256 on 10-digit phone numbers (trivial to brute-force). | Keyed **HMAC-SHA-256** using server-side `HMAC_SECRET_KEY` (never committed to Git). |

## 3. Masking Methods Specification
- **`ALLOW`:** Return value unchanged.
- **`REDACT`:** Replace non-null value with `"REDACTED"` (`NULL` remains `NULL` unless `mask_nulls=True` is configured, in which case `NULL` also returns `"REDACTED"`).
- **`PARTIAL_MASK`:**
  - *Phone:* Keep first 2 and last 2 digits (`9876543210` -> `98XXXXXX10`).
  - *Card:* Keep first 4 and last 4 digits (`4111111111111111` -> `4111-XXXX-XXXX-1111`).
  - *Email:* Mask local part (`anita.rao@bank.com` -> `a***@bank.com`).
  - *Text (`type: "text"`):* Inline deterministic regex masking for embedded cards, emails, phones, PAN (`[PAN_REDACTED]`), and Aadhaar (`[AADHAAR_REDACTED]`) inside free-text fields.
- **`NUMERIC_BUCKET`:** Map numeric values into configurable range buckets (e.g., `0-10,000`, `10,000-50,000`, `50,000+`).
- **`NUMERIC_ROUND`:** Round numeric values to a configurable precision (e.g., nearest `1,000`).
- **`HMAC_PSEUDONYM`:** `HMAC-SHA-256(HMAC_SECRET_KEY, str(value))` truncated to a 16-hex token (e.g., `ps_a1b2c3d4e5f60718`).
- **`DENY`:** Reject the entire query with `403 Forbidden`.
