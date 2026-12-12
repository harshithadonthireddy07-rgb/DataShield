# Database Design — DataShield

**Last Updated:** 2026-12-12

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

## 3. Target Database (Saffron Bank — Pending Local Verification)
- **Known from Official Brief & Design Doc:** 9 synthetic tables (`branches`, `customers`, `KYC records`, `international customers`, `accounts`, `cards`, `transactions` [~100k rows], `support tickets`, `loan applications`).
- **Verification Plan:** Exact table names, column names, types, and foreign keys will be documented after inspecting the supplied SQLite file in `data/` during Phase 2.
