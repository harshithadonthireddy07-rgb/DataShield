# ADR-001: Modular Monolith Architecture & Core Tech Stack

- **Decision ID:** `ADR-001`
- **Date:** 2026-12-12
- **Status:** Accepted

## Context
We are building **DataShield** for the ZENITH 2K26 `BFSI-01` hackathon. The system must auto-tag sensitive columns (`PII_HIGH`, `FINANCIAL_CONFIDENTIAL`) without mandatory AI/ML, enforce role-based dynamic masking on at least two DB backends (SQLite and PostgreSQL) without modifying source data, and provide an auditable demo UI.

## Decision
1. **Architecture:** Modular Monolith (FastAPI backend + Streamlit frontend) with strict separation between Target Bank DB and DataShield Metadata DB.
2. **Backend:** Python + FastAPI + Pydantic v2.
3. **DB Layer:** SQLAlchemy 2.x (read-only target engine + metadata engine).
4. **SQL Parsing:** SQLGlot (paired with custom allowlist validator and column lineage resolver).
5. **Classifier:** Deterministic regex, column-name dictionaries, and value-pattern rules (zero ML).
6. **Frontend:** Streamlit thin client calling FastAPI over HTTP/JSON.

## Alternatives Considered
- Microservices (unnecessary operational complexity for a hackathon).
- React/Next.js frontend (slower to build than Streamlit for data tables and role-switching demos).
- Presidio/spaCy NER (explicitly not required by BFSI-01 and introduces non-determinism/heavy deps).

## Consequences
- Fast local iteration and clean module boundaries.
- Streamlit must never hold DB credentials or enforce security; FastAPI is the sole security boundary.
