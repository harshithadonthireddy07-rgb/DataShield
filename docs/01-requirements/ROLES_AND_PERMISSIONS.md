# Roles and Permissions — DataShield

**Last Updated:** 2026-12-18

> **Note:** Role policies below are DataShield demo defaults. An Administrator can configure and override them per role, tag, or column.

## 1. Role Definitions

| Role | Primary Goal | Allowed UI Pages | Target DB Query Access | Audit Log Access |
| :--- | :--- | :--- | :--- | :--- |
| **Admin** (`admin`) | Connect sources, run discovery, review/override tags, configure policies, simulate, view audits. | Admin Dashboard, Data Sources, Discovery Review, Role Policies, Policy Simulator, Query Workbench, Audit Explorer | **No bypass** — subject to explicit policy if querying workbench; admin actions are audited. | Full read access to audit events (no raw PII). |
| **Support** (`support`) | Resolve customer complaints using minimal necessary contact/card details. | Query Workbench | Pre-approved templates & constrained builder (`SELECT` only). | None. |
| **Analyst** (`analyst`) | Analyze financial/transaction trends without unnecessary identity exposure. | Query Workbench | Pre-approved templates & constrained builder (`SELECT` only). | None. |
| **Auditor** (`auditor`) | Inspect access logs, denials, and policy changes for compliance oversight. | Audit Explorer | None (or strictly restricted if explicitly granted). | Read-only access to audit events; **does not** grant raw PII access. |

## 2. Default Demo Policy Matrix (Illustrative Baseline)

| Data Sensitivity / Field Type | Support | Analyst | Auditor |
| :--- | :--- | :--- | :--- |
| **Non-sensitive / Public** (e.g., `branch_id`, `ticket_status`, `created_at`) | `ALLOW` | `ALLOW` | `DENY` (Query Workbench) |
| **`PII_HIGH` — Name** (`cust_nm`, `name_on_card`) | `ALLOW` or `PARTIAL_MASK` | `HMAC_PSEUDONYM` or `REDACT` | `DENY` |
| **`PII_HIGH` — Phone / Email** (`mob_no`, `emailid`) | `PARTIAL_MASK` (`98XXXXXX10`) | `REDACT` or `HMAC_PSEUDONYM` | `DENY` |
| **`PII_HIGH` — Gov IDs / KYC** (`pan`, `aadhaar`, `dob_dt`) | `REDACT` or `DENY` | `HMAC_PSEUDONYM` or `DENY` | `DENY` |
| **`FINANCIAL_CONFIDENTIAL` — Card No** (`CARD_NO`) | `PARTIAL_MASK` (`4111-XXXX-XXXX-1111`) | `HMAC_PSEUDONYM` | `DENY` |
| **`FINANCIAL_CONFIDENTIAL` — Numeric** (`balance`, `loan_amount`, `tx_amount`) | `NUMERIC_ROUND` or `REDACT` | `NUMERIC_BUCKET` or `NUMERIC_ROUND` | `DENY` |
| **Unclassified / Unreviewed Column** | `DENY` | `DENY` | `DENY` |

## 3. Conflict & Precedence Rules
1. **Column-specific policy overrides tag-wide policy** for the same role.
2. **At equal specificity**, `DENY` wins over masking, which wins over `ALLOW`.
3. **Across multiple assigned roles**, **deny-wins** (most restrictive action applies: `DENY` > `REDACT` > `PARTIAL_MASK`/`NUMERIC_BUCKET`/`NUMERIC_ROUND`/`HMAC_PSEUDONYM` > `ALLOW`).
4. **Unclassified or unreviewed columns** always resolve to `DENY`.
