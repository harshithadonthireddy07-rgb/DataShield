# Project Understanding — DataShield

**Last Updated:** 2026-12-18  
**Status:** Implemented & Verified

## 1. Executive Summary
**DataShield** is a role-aware dynamic data masking gateway for banking databases, built for **ZENITH 2K26 (BFSI-01)**. It enables multiple internal banking roles (Administrator, Customer Support, Analyst, Auditor) to query the same underlying synthetic Saffron Bank database while dynamically masking, pseudonymising, or denying sensitive columns (`PII_HIGH` and `FINANCIAL_CONFIDENTIAL`) at query time—without modifying or duplicating the source tables.

## 2. Core Problem Being Solved
From our Round 1 PPT and problem analysis, three root causes drive this system:
1. **P1 (Discovery Gap):** Sensitive fields are spread across 9 interconnected tables (often with abbreviated or uppercase column names) and are not consistently identified.
2. **P2 (Over-Exposure):** Different internal teams need different levels of data access, yet standard database queries return the same raw values to every role.
3. **P3 (Integrity & Audit Risk):** Mutating or copying source tables to mask data is operationally risky, and direct DB access lacks centralized, field-level auditability.

## 3. Proposed Solution Overview
DataShield acts as a **controlled backend query and policy gateway** sitting between users and the target database:
1. **Schema & Sample Scanner:** Inspects target database metadata and bounded sample rows using deterministic regex, dictionaries, and heuristics to propose `PII_HIGH` and `FINANCIAL_CONFIDENTIAL` tags with evidence and confidence scores.
2. **Admin Review & Policy Configuration:** Administrators review/override proposed classifications and define role-based policies (Allow, Redact, Partial Mask, Range Bucket, Round, Keyed HMAC Pseudonym, or Deny).
3. **Secure Query Gateway:** Employees interact via a Streamlit Query Workbench (pre-approved templates and a constrained query builder). FastAPI authenticates the user, resolves roles server-side, parses/validates the SQL via SQLGlot, resolves column lineage, blocks inference via `WHERE`/`ORDER BY`/`GROUP BY`/`HAVING`/`JOIN ON` on any masked or denied columns (`DENY` and `MASK`), executes the query via a read-only DB connection with timeout enforcement, and masks results in-memory before returning JSON.
4. **Fail-Closed Audit Trail:** Every allowed, masked, and denied query—plus admin classification/policy changes—is recorded in a separate metadata database without ever logging raw PII or secrets.

## 4. Confirmed Facts vs. Decisions vs. Assumptions

| Category | Item | Source |
| :--- | :--- | :--- |
| **Confirmed (Official)** | Exact sensitivity tags: `PII_HIGH`, `FINANCIAL_CONFIDENTIAL` | Official BFSI-01 Brief |
| **Confirmed (Official)** | Rule-based/regex detection (no AI/ML required) | Official BFSI-01 Brief |
| **Confirmed (Official)** | 9 synthetic Saffron Bank tables (~100k transactions) | Official BFSI-01 Brief |
| **Confirmed (Official)** | Must work on at least 2 DB backends; raw tables untouched | Official BFSI-01 Brief |
| **Confirmed (Decision)** | FastAPI backend + Streamlit frontend + SQLAlchemy + SQLGlot | Architecture PDF & Round 1 PPT |
| **Confirmed (Decision)** | SQLite first, PostgreSQL second (MySQL optional post-MVP) | Architecture PDF & Round 1 PPT |
| **Confirmed (Decision)** | Reject `DENY` and `MASK` columns in `WHERE`/`ORDER BY`/`GROUP BY`/`HAVING`/`JOIN ON` | Security Hardening (`7f31f80`) |
| **Confirmed (Decision)** | Unclassified/unreviewed columns default to `DENY` | User Decision (2026-12-12) |
| **Confirmed (Decision)** | Multi-role conflict resolution: **deny-wins** (most restrictive) | User Decision (2026-12-12) |
| **Confirmed (Decision)** | Include basic **Auditor** role in MVP | User Decision (2026-12-12) |
| **Confirmed (Decision)** | Employee Workbench: pre-approved templates + constrained builder | User Decision (2026-12-12) |
| **Confirmed (Decision)** | Numeric `FINANCIAL_CONFIDENTIAL` supports bucketing, rounding, redaction | User Decision (2026-12-12) |
| **Verified (Implemented)** | Exact column names/types of the 9 Saffron Bank tables (129,260 rows) | `scripts/inspect_saffron_schema.py` & [DATABASE_DESIGN.md](../02-architecture/DATABASE_DESIGN.md) |
| **Verified (Implemented)** | PostgreSQL loader & live parity tests (8/8 passing) | `scripts/load_saffron_to_postgres.py` & `tests/integration/test_postgres_parity.py` |
| **Verified (Implemented)** | Local Python venv + Docker Compose (`Dockerfile.backend`, `Dockerfile.frontend`) + GitHub Actions CI | `docker-compose.yml` & `.github/workflows/ci.yml` |
