# Technology Stack & Architectural Decisions — DataShield

**Last Updated:** 2026-12-12

For every major technology choice, we document what we chose, why, alternatives considered, trade-offs, and limitations.

## 1. Backend Framework: FastAPI + Pydantic v2
- **Why:** High-performance typed Python API, automatic OpenAPI/Swagger docs (doubles as an API Postman/evaluation suite), clean dependency injection for auth and DB sessions.
- **Alternatives Considered:** Flask (requires extra extensions for validation/OpenAPI), Django/DRF (heavier ORM assumptions when we need raw SQLAlchemy Core + SQLGlot).
- **Advantages:** Fast development, strict request/response schemas, easy unit testing with `httpx`/`TestClient`.
- **Disadvantages / Limitations:** Requires manual wiring of auth/RBAC dependencies compared to Django's built-in admin.

## 2. Frontend Framework: Streamlit
- **Why:** Official BFSI-01 brief explicitly lists "low-code Streamlit dashboard" as a recommended pack; ideal for building multi-page Admin/Employee/Auditor workflows and a live role switcher quickly.
- **Alternatives Considered:** React/Next.js (much higher UI/build overhead for a hackathon), CLI-only (less visually compelling for judges).
- **Advantages:** Rapid iteration, native dataframe/table rendering, Python-only codebase.
- **Disadvantages / Limitations:** Must strictly enforce that Streamlit is a **thin client** calling FastAPI—never holding DB credentials or performing masking.

## 3. Database Abstraction: SQLAlchemy 2.x
- **Why:** Provides a single dialect-aware engine/connection layer across **SQLite** and **PostgreSQL**, fulfilling the mandatory two-backend requirement cleanly.
- **Alternatives Considered:** Separate `sqlite3` and `psycopg` drivers (duplicates connection/execution code), raw ODBC.
- **Advantages:** Connection pooling, parameterized query binding, reflection/inspector APIs for `schema_scanner.py`.
- **Disadvantages / Limitations:** Dialect differences (e.g., identifier quoting, type names) still require parity testing across SQLite and PostgreSQL.

## 4. SQL Parsing & Lineage: SQLGlot
- **Why:** Dialect-aware SQL parser and AST builder supporting SQLite and PostgreSQL without executing queries against the database.
- **Alternatives Considered:** Regex-based SQL filtering (easily bypassed), `sqlparse` (tokenizes SQL but lacks deep semantic AST/lineage capabilities).
- **Advantages:** Accurate AST traversal to inspect `SELECT`, `FROM`, `JOIN`, `WHERE`, `ORDER BY`, `GROUP BY`, aliases, and expressions.
- **Disadvantages / Limitations:** **Not a security boundary by itself**; security relies on our strict allowlist validator, lineage resolver, and read-only DB user.

## 5. Classification Engine: Deterministic Regex, Dictionaries & Rules
- **Why:** Official BFSI-01 brief states *"AI / ML Requirement: NO, Regex and rule-based detection by design"*. Deterministic rules are fast, explainable, and have zero model-download/GPU overhead.
- **Alternatives Considered:** Presidio/spaCy NER (adds heavy dependencies and non-deterministic false negatives/positives).
- **Advantages:** Transparent evidence strings, predictable performance, easy to tune for abbreviated banking columns (`cust_nm`, `mob_no`, `CARD_NO`).
- **Disadvantages / Limitations:** Free-text fields (e.g., support ticket descriptions) may contain embedded PII not obvious from column names; mitigated via bounded sample scanning and human review.

## 6. Security & Cryptography: Argon2id + PyJWT + HMAC-SHA-256
- **Why:** Argon2id is the modern password-hashing standard; PyJWT provides stateless short-lived auth tokens; keyed HMAC-SHA-256 enables deterministic pseudonymisation (preserving joinability for Analysts without exposing raw IDs).
- **Alternatives Considered:** Plain SHA-256 (vulnerable to rainbow/dictionary attacks on bounded IDs like phone numbers), bcrypt.
- **Advantages:** Strong cryptographic hygiene.
- **Disadvantages / Limitations:** HMAC is **pseudonymisation**, not anonymisation; rotating `HMAC_SECRET_KEY` changes pseudonyms.
