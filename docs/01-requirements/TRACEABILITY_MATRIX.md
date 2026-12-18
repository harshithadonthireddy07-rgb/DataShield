# Requirements Traceability Matrix — DataShield

**Last Updated:** 2026-12-18

| Req ID | Description | Implementing Modules | Planned Tasks | Test Cases |
| :--- | :--- | :--- | :--- | :--- |
| **FR-001** | Target Data Source Management | `api/v1/sources.py`, `db/target_engine.py` | `TASK-004`, `TASK-005` | `TC-001` |
| **FR-002** | Automated Schema & Sample Discovery | `services/schema_scanner.py`, `api/v1/discovery.py` | `TASK-007` | `TC-002` |
| **FR-003** | Deterministic Sensitivity Classification | `services/classifier.py` | `TASK-008` | `TC-003` |
| **FR-004** | Classification Human Review & Override | `api/v1/classifications.py`, `api/v1/discovery.py` | `TASK-009` | `TC-004` |
| **FR-005** | Auth & Server-Side Role Resolution | `core/security.py`, `api/v1/auth.py` | `TASK-010`, `TASK-011` | `TC-005` |
| **FR-006** | Role-Based Masking Policy Management | `api/v1/policies.py` | `TASK-012` | `TC-006` |
| **FR-007** | Deterministic Policy Evaluation | `services/policy_engine.py` | `TASK-013` | `TC-007` |
| **FR-008** | Dynamic Data Masking Functions | `services/masking_engine.py` | `TASK-014`, `TASK-015` | `TC-008`, `TC-009` |
| **FR-009** | Secure Query Gateway & SQL Validation | `services/sql_validator.py`, `services/column_lineage.py` | `TASK-016`, `TASK-017` | `TC-010`, `TC-011` |
| **FR-010** | Read-Only Execution & Source Integrity | `services/query_executor.py`, `api/v1/queries.py` | `TASK-018` | `TC-012` |
| **FR-011** | Multi-Backend Parity (SQLite & PostgreSQL) | `db/target_engine.py`, `services/sql_validator.py` | `TASK-021` | `TC-014` |
| **FR-012** | Fail-Closed Audit Logging | `services/audit_service.py` | `TASK-019` | `TC-013` |
| **FR-013** | Policy Simulator | `api/v1/policies.py`, `frontend/views/5_Policy_Simulator.py` | `TASK-024` | `TC-015` |
| **FR-014** | Employee Query Workbench | `frontend/views/6_Query_Workbench.py` | `TASK-025` | `TC-016` |
| **FR-015** | Auditor Read-Only Audit Explorer | `api/v1/audit.py`, `frontend/views/7_Audit_Explorer.py` | `TASK-020`, `TASK-026` | `TC-017` |
| **SEC-001..008** | Security Boundaries, Inference Guard, Crypto, No-PII Logs | `security.py`, `sql_validator.py`, `policy_engine.py`, `masking_engine.py`, `audit_service.py` | `TASK-010`..`TASK-019`, `TASK-027` | `TC-005`..`TC-013`, `TC-018` |
| **NFR-001..007** | Performance, Limits, Parity, Maintainability | All backend services & CI | `TASK-021`, `TASK-028`, `TASK-029` | `TC-014`, `TC-019` |
