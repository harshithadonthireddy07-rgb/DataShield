# Milestones — DataShield

**Last Updated:** 2026-12-12

| Milestone | Target Phase(s) | Definition of Done | Verification Gate |
| :--- | :--- | :--- | :--- |
| **M1: Foundation & Vertical Slice** | Phases 1–2 | Repo initialized, Metadata DB ready, Saffron Bank SQLite connected read-only, schema verified. | `GET /health` + `POST /sources/{id}/test` pass; `DATABASE_DESIGN.md` updated with exact 9 tables. |
| **M2: Discovery & Classification** | Phase 3 | Automated scanner tags `PII_HIGH` and `FINANCIAL_CONFIDENTIAL` with bounded samples; Admin can review/override. | Precision/recall >= 90% on labelled reference columns; unreviewed columns default to `DENY`. |
| **M3: Core Security Gateway** | Phases 4–7 | Auth, server-side RBAC, deny-wins policy engine, all masking functions, SQLGlot + inference guard, and fail-closed audit working end-to-end on SQLite. | 100% unit & security bypass tests pass; source DB checksums unchanged. |
| **M4: Multi-Backend Parity** | Phase 8 | Identical discovery, masking, policy, and audit behaviour verified on **PostgreSQL**. | Shared integration suite passes on both SQLite and PostgreSQL. |
| **M5: Full UI & Demo Ready** | Phases 9–10 | Streamlit Admin, Employee Workbench, and Auditor Explorer complete; Docker/CI green; demo rehearsed. | Evaluator completes end-to-end demo script without manual DB edits. |
