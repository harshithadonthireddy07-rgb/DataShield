# ADR-002: Security Edge Cases & MVP Scope Boundaries

- **Decision ID:** `ADR-002`
- **Date:** 2026-12-12
- **Status:** Accepted

## Context
During planning, several security edge cases and scope questions required explicit architectural decisions before implementation.

## Decisions
1. **Inference Guard (`WHERE` / `ORDER BY` / `GROUP BY`):** Reject any query referencing `DENY` or `REDACT` columns in `WHERE`, `ORDER BY`, `GROUP BY`, `HAVING`, or `JOIN ON` clauses to prevent indirect inference attacks. *(Amended 2026-12-18, commit `7f31f80`: expanded `blocks_inference_clauses` to block **all masked columns** — `DENY` and `MASK` — in filter, sort, group, and join clauses.)*
2. **Unclassified / Unreviewed Columns:** Default to `DENY` until an Administrator reviews and approves the column's classification.
3. **Multi-Role Conflict Resolution:** Apply **deny-wins** (most restrictive permission across all assigned roles).
4. **Auditor Role:** Included in MVP with read-only access to `/api/v1/audit` and Audit Explorer UI, without automatic access to raw PII.
5. **Employee Query Workbench:** MVP supports pre-approved query templates and a constrained query builder (no unrestricted free-form SQL); all queries are still independently validated by the backend.
6. **Numeric `FINANCIAL_CONFIDENTIAL` Masking:** Support configurable **range bucketing**, **rounding**, and **full redaction** per role/field/tag.

## Consequences
- Strong defense-in-depth against SQL inference and privilege escalation.
- Narrower, safer MVP query surface that is realistic to harden and test within hackathon timelines.
