# DataShield — Smart Data Masking System for PII Protection

**ZENITH 2K26 | Problem Statement `BFSI-01` | Team Ignite (`ZE2K26329`)**

DataShield is a role-aware dynamic data masking gateway for banking databases. It automatically discovers and tags sensitive columns (`PII_HIGH` and `FINANCIAL_CONFIDENTIAL`) using deterministic rules, and dynamically masks, pseudonymises, or denies query results based on the authenticated user's role—without ever modifying the underlying source database.

## Current Status
- **Phase:** Project Initialization & Engineering Planning Complete (Implementation Not Started)
- **Target Backends:** SQLite (first), PostgreSQL (second)
- **Stack:** Python, FastAPI, SQLAlchemy, SQLGlot, Streamlit

## Documentation Index
- **Understanding & Gap Analysis:** [PROBLEM_STATEMENT.md](docs/00-project-understanding/PROBLEM_STATEMENT.md) | [PROJECT_UNDERSTANDING.md](docs/00-project-understanding/PROJECT_UNDERSTANDING.md) | [GAP_ANALYSIS.md](docs/00-project-understanding/GAP_ANALYSIS.md)
- **Requirements:** [FUNCTIONAL_REQUIREMENTS.md](docs/01-requirements/FUNCTIONAL_REQUIREMENTS.md) | [NON_FUNCTIONAL_REQUIREMENTS.md](docs/01-requirements/NON_FUNCTIONAL_REQUIREMENTS.md) | [ROLES_AND_PERMISSIONS.md](docs/01-requirements/ROLES_AND_PERMISSIONS.md) | [USE_CASES.md](docs/01-requirements/USE_CASES.md) | [TRACEABILITY_MATRIX.md](docs/01-requirements/TRACEABILITY_MATRIX.md)
- **Architecture & Security:** [SYSTEM_ARCHITECTURE.md](docs/02-architecture/SYSTEM_ARCHITECTURE.md) | [TECH_STACK.md](docs/02-architecture/TECH_STACK.md) | [DATABASE_DESIGN.md](docs/02-architecture/DATABASE_DESIGN.md) | [API_DESIGN.md](docs/02-architecture/API_DESIGN.md) | [DATA_FLOW.md](docs/02-architecture/DATA_FLOW.md) | [SECURITY_DESIGN.md](docs/02-architecture/SECURITY_DESIGN.md)
- **Roadmap & Tasks:** [DEVELOPMENT_ROADMAP.md](docs/03-planning/DEVELOPMENT_ROADMAP.md) | [TASK_BREAKDOWN.md](docs/03-planning/TASK_BREAKDOWN.md) | [TEAM_RESPONSIBILITIES.md](docs/03-planning/TEAM_RESPONSIBILITIES.md) | [MILESTONES.md](docs/03-planning/MILESTONES.md) | [DEPENDENCIES.md](docs/03-planning/DEPENDENCIES.md)
- **Tracking & Decisions:** [PROJECT_TRACKER.md](docs/04-tracking/PROJECT_TRACKER.md) | [IMPLEMENTATION_LOG.md](docs/04-tracking/IMPLEMENTATION_LOG.md) | [ADR-001](docs/05-decisions/ADR-001-modular-monolith-and-tech-stack.md) | [ADR-002](docs/05-decisions/ADR-002-security-edge-cases-and-scope.md)
- **Testing & Demo:** [TEST_PLAN_AND_RESULTS.md](docs/06-testing/TEST_PLAN_AND_RESULTS.md)
