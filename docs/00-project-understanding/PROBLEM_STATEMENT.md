# Problem Statement — ZENITH 2K26 | BFSI-01

> **Source of Truth:** Official ZENITH 2K26 problem statement fetched from `https://www.zenith2k26.tech/problem-statements/?id=BFSI-01` (12 December 2026).

## 1. Official Problem Metadata
- **Event:** ZENITH 2K26 — The AI Voyage (MLR Institute of Technology, Hyderabad)
- **Track / Domain:** BFSI (Banking, Financial Services, and Insurance)
- **Problem ID:** `BFSI-01`
- **Title:** Smart Data Masking System for PII Protection
- **Team:** Team Ignite (`ZE26B12`, MLR Institute of Technology)

## 2. Official Objective
> "Security and database engineering: auto-tag sensitive columns from schema and sample rows, then mask query results by user role without changing the stored data."

## 3. Official Context
> "Banks and financial institutions store vast amounts of sensitive Personally Identifiable Information (PII) and confidential financial records across interconnected database tables. Different internal teams, such as customer support, analysts, auditors, and database administrators need to query the same database, yet exposing raw sensitive fields to every role creates severe privacy and compliance risks. Copying or mutating underlying tables is impractical and error-prone, making dynamic, role-aware query masking essential."

## 4. Official Resources & Dataset Description
- **Fictional Bank Database (Saffron Bank):** 9 interconnected tables (`customers`, `KYC`, `accounts`, `cards`, `~100k transactions`, `support tickets`, and related entities).
- **Database Support Provided:** SQLite, PostgreSQL, and MySQL backends.
- **Data Nature:** All records are strictly synthetic; no real customer data is included.

*(Note: The synthetic Saffron Bank SQLite dataset `data/saffron_bank.db` — 9 tables, 129,260 rows — is placed in the Git-ignored `data/` directory and verified across SQLite and PostgreSQL.)*

## 5. Official Constraints
1. **AI / ML Requirement:** **NO** — Regex and rule-based detection by design; NER models are an optional extra.
2. **Source Data Integrity:** Underlying raw database tables must remain completely intact and unmodified at all times.
3. **Multi-Backend Support:** The masking solution must operate cleanly on **at least two database backends**.
4. **Technical Scope & Skills:** SQL and database internals (views, proxies, query interception), role-based access control (RBAC), and backend engineering.

## 6. Official Deliverables & Expected Outcomes
- **Delivery Format ("Pack"):** CLI tool, API Postman suite, or low-code Streamlit dashboard.
- **Natural Fit:** A role switcher showing the same query masked differently depending on the active user role.
- **Expected Outcomes:**
  1. Accurate automatic sensitivity tagging of columns with exact tags `PII_HIGH` and `FINANCIAL_CONFIDENTIAL` derived from schema metadata and sample rows.
  2. Role-based dynamic masking supporting redaction, partial masking (e.g., `4111-XXXX-XXXX-1111`), and hashing according to user role.
  3. Verified operation across at least two database backends without altering the underlying stored data.
  4. A complete audit trail logging access and masking activity.
