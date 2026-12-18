# API Design — DataShield (`/api/v1`)

**Last Updated:** 2026-12-18

All endpoints (except `/health` and `/api/v1/auth/login`) require a valid `Authorization: Bearer <token>` header. Roles are **always** resolved server-side from the authenticated user's DB record.

## 1. Endpoint Contract Summary

| Method & Path | Purpose | Allowed Roles | Key Request / Response |
| :--- | :--- | :--- | :--- |
| `GET /health` | Operational health check (metadata DB status) | Public | `{ "status": "ok" }` |
| `POST /api/v1/auth/login` | Authenticate user, return short-lived JWT | Public (Rate-limited) | Req: `{ username, password }` -> Resp: `{ access_token, token_type }` |
| `GET /api/v1/me` | Return authenticated user & server-resolved roles | Any Authenticated | `{ username, roles: [...] }` |
| `GET /api/v1/sources` | List configured target data sources | `admin` | `[{ id, name, dialect, enabled }]` |
| `POST /api/v1/sources/{id}/test` | Test read-only connectivity to target source | `admin` | `{ ok, dialect, table_count }` |
| `POST /api/v1/sources/{id}/scan` | Trigger schema & bounded-sample discovery (audited) | `admin` | `{ scan_id, status, tables_scanned, columns_tagged }` |
| `GET /api/v1/scans` | List historical scan runs (filterable by `source_id`, `status`, `limit`) | `admin` | `[{ id, source_id, status, started_at, completed_at, schema_fingerprint }]` |
| `GET /api/v1/scans/{id}` | Get scan run details & proposed classifications | `admin` | `{ scan_id, fingerprint, classifications: [...] }` |
| `GET /api/v1/scans/{base_scan_id}/compare/{target_scan_id}` | Compare two historical scan snapshots | `admin` | `{ base_scan_id, target_scan_id, added, removed, changed, unchanged_count }` |
| `POST /api/v1/scans/{id}/bulk-approve` | Atomically bulk-approve pending classifications in a scan (audited) | `admin` | Req: `{ min_confidence, include_proposed_tags }` -> Resp: `{ scan_id, approved_count, skipped_count }` |
| `PATCH /api/v1/classifications/{id}` | Approve or override a column's sensitivity tag (audited) | `admin` | Req: `{ approved_tag, review_status }` -> Resp: updated record |
| `GET /api/v1/policies` | List masking policies | `admin` | `[{ id, role, target_type, target_value, action, method, params }]` |
| `POST /api/v1/policies` | Create or update a masking policy | `admin` | Req: policy payload -> Resp: saved policy (audited) |
| `POST /api/v1/policies/simulate` | Preview masking on sample row across roles (audited) | `admin` | Req: `{ source_id, table, roles }` -> Resp: per-role masked preview |
| `POST /api/v1/policies/verify` | Run deterministic security checks on candidate policy before activation (audited) | `admin` | Req: policy payload -> Resp: `{ passed, checks, preview }` |
| `GET /api/v1/queries/templates` | List pre-approved query templates for workbench | `support`, `analyst`, `admin` | `[{ id, name, description, params_schema }]` |
| `POST /api/v1/queries/execute` | Execute template or constrained builder query through gateway (`ALLOW_RAW_SQL=false` rejects raw SQL) | `support`, `analyst`, `admin` | Req: `{ source_id, template_id / query_spec, params }` -> Resp: `{ columns, rows, masking_applied, audit_id }` |
| `GET /api/v1/audit` | Search/filter audit events (no raw PII) | `admin`, `auditor` | Query: `actor, role, decision, from, to` -> Resp: `[audit_events]` |

## 2. Error Handling Contract
- `400 Bad Request`: Unsupported SQL construct, `SELECT *`, ambiguous column, or invalid template parameters.
- `401 Unauthorized`: Missing, expired, or invalid JWT (generic error message on login failure).
- `403 Forbidden`: Insufficient role for endpoint, query requests a `DENY` column, or query filters/sorts/groups/joins on any `DENY` or `MASK` column.
- `500 / 503`: Fail-closed if audit logging fails or target DB is unreachable (never leaks stack traces or raw PII).
