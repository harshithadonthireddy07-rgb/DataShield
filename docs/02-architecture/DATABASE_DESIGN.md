# Database Design — DataShield

**Last Updated:** 2026-12-18

## 1. Dual-Database Architecture
DataShield strictly separates the **Target Bank Database** from the **DataShield Metadata Database**:
1. **Target Database (`TARGET_DATABASE_URL`):** Contains the synthetic Saffron Bank schema (9 tables, ~129,260 rows including ~100k transactions). Accessed **exclusively via a read-only connection/account**. Never modified.
2. **Metadata Database (`METADATA_DATABASE_URL`):** Stores DataShield's operational state (users, roles, sources, scans, classifications, policies, audit events). Uses SQLite locally (`datashield_metadata.db`) and PostgreSQL in persistent/containerized deployments.

## 2. Metadata Entity-Relationship Design

```mermaid
erDiagram
    users ||--o{ user_roles : has
    roles ||--o{ user_roles : assigned_to
    roles ||--o{ masking_policies : governs
    data_sources ||--o{ scan_runs : scanned_by
    data_sources ||--o{ column_classifications : contains
    scan_runs ||--o{ column_classifications : produces

    users {
        int id PK
        string username UK
        string password_hash
        bool is_active
        datetime created_at
    }
    roles {
        int id PK
        string role_name UK
        string description
    }
    user_roles {
        int user_id FK
        int role_id FK
    }
    data_sources {
        int id PK
        string name UK
        string dialect
        string secret_reference
        bool enabled
    }
    scan_runs {
        int id PK
        int source_id FK
        datetime started_at
        datetime completed_at
        string status
        string schema_fingerprint
    }
    column_classifications {
        int id PK
        int source_id FK
        int scan_run_id FK
        string table_name
        string column_name
        string proposed_tag
        string approved_tag
        float confidence
        string evidence
        string review_status
        string reviewed_by
    }
    masking_policies {
        int id PK
        int role_id FK
        string target_type
        string target_value
        string action
        string method
        string params_json
        int priority
        bool enabled
    }
    audit_events {
        int id PK
        datetime timestamp
        string actor
        string roles_snapshot
        string source_name
        string query_fingerprint
        string tables_columns_json
        string decision
        string masking_actions_json
        int row_count
        int duration_ms
    }
```

> **Historical Scan Snapshots:** `column_classifications` enforces `uq_scan_source_table_col (scan_run_id, source_id, table_name, column_name)` with index `ix_col_class_source_scan` so each `scan_runs` record preserves an independent snapshot for scan-to-scan comparison (`GET /api/v1/scans/{base_scan_id}/compare/{target_scan_id}`). The query gateway resolves approved tags from the latest `COMPLETED` scan.

## 3. Target Database (Saffron Bank — Verified `data/saffron_bank.db`)
Verified on **2026-12-13** via read-only inspection (`scripts/inspect_saffron_schema.py`): **9 tables, 129,260 total rows**.

| Table | Rows | Columns | Notable Sensitive / Challenging Fields |
| :--- | ---: | ---: | :--- |
| `accounts` | 8,000 | 14 | `account_no`, `customer_id`, `ifsc`, `curr_bal`, `nominee_nm`, `od_limit_inr`, `extra_info` |
| `branches` | 60 | 11 | `branch_code`, `ifsc`, `branch_phone`, `branch_email`, `addr` |
| `cards` | 6,000 | 14 | Uppercase columns: `CARD_NO`, `NAME_ON_CARD`, `EXP_MM`, `EXP_YYYY`, `CREDIT_LIMIT`, `OUTSTANDING_AMT` |
| `customers` | 5,000 | 20 | `customer_id`, `cust_nm`, `dob_dt`, `mob_no`, `emailid`, `addr_line1`, `addr_line2`, `pita_nm`, `alt_mob` |
| `international_customers` | 300 | 12 | `customer_id`, `ssn`, `us_addr`, `us_phone`, `us_zip`, `tin_country` |
| `kyc_records` | 5,400 | 11 | `kyc_id`, `customer_id`, `pan_no`, `aadhaar_no`, `kyc_meta` |
| `loan_applications` | 1,500 | 15 | `amt_requested_inr`, `declared_income_inr`, `sanctioned_amt_inr`, `credit_score`, `col_7` (generic name), `remarks` |
| `support_tickets` | 3,000 | 11 | `ticket_id`, `customer_id`, `ticket_text`, `notes` (free-text) |
| `transactions` | 100,000 | 12 | `txn_id`, `account_no`, `amount_inr`, `counterparty`, `narration`, `bal_after` |
