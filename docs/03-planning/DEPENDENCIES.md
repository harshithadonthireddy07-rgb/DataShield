# Task Dependencies & Critical Path — DataShield

**Last Updated:** 2026-12-12

## Critical Path
`TASK-001` (Setup) -> `TASK-002` (FastAPI Core) -> `TASK-003` / `TASK-004` (Dual DB Engines) -> `TASK-007` / `TASK-008` (Scanner & Classifier) -> `TASK-010` / `TASK-011` (Auth & RBAC) -> `TASK-013` (Policy Engine) -> `TASK-016` / `TASK-017` (SQLGlot & Inference Guard) -> `TASK-018` (Query Execution) -> `TASK-019` (Fail-Closed Audit) -> `TASK-021` (Postgres Parity) -> `TASK-025` (Employee Workbench) -> `TASK-027` (Security Validation).

## Parallelizable Workstreams (Once `TASK-002` & `TASK-003` Complete)
- **Stream A (Discovery):** `TASK-004` -> `TASK-006` / `TASK-007` -> `TASK-008` -> `TASK-009`
- **Stream B (Auth & Policies):** `TASK-010` -> `TASK-011` -> `TASK-012`
- **Stream C (Masking & SQL Parser):** `TASK-014` -> `TASK-015` and `TASK-016` (pure domain logic, no DB dependency)
- **Stream D (Frontend Shell):** `TASK-022` can start as soon as `TASK-011` (`/auth/login`, `/me`) is ready.

## External Blocker to Monitor
- **Saffron Bank Dataset ZIP:** Required locally in `data/` for `TASK-006` (exact 9-table schema verification) and `TASK-021` (PostgreSQL setup scripts). Pure domain tasks (`TASK-001`–`TASK-003`, `TASK-010`, `TASK-014`–`TASK-016`) are **not** blocked by the dataset.
