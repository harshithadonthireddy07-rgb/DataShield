"""SQLAlchemy 2.x ORM models for the DataShield Metadata Database."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Base class for all DataShield metadata models."""


class User(Base):
    """Authenticated DataShield user (no plaintext passwords)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    roles: Mapped[list["Role"]] = relationship(
        secondary="user_roles",
        back_populates="users",
        lazy="selectin",
    )


class Role(Base):
    """RBAC role (admin, support, analyst, auditor)."""

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), default="", nullable=False)

    users: Mapped[list["User"]] = relationship(
        secondary="user_roles",
        back_populates="roles",
    )
    policies: Mapped[list["MaskingPolicy"]] = relationship(back_populates="role")


class UserRole(Base):
    """Many-to-many association between users and roles."""

    __tablename__ = "user_roles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    role_id: Mapped[int] = mapped_column(
        ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True
    )


class DataSource(Base):
    """Configured target database source reference (no raw secrets stored here)."""

    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    dialect: Mapped[str] = mapped_column(String(30), nullable=False)  # sqlite | postgresql
    secret_reference: Mapped[str] = mapped_column(String(100), nullable=False)  # env var key
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    scan_runs: Mapped[list["ScanRun"]] = relationship(back_populates="source")
    classifications: Mapped[list["ColumnClassification"]] = relationship(back_populates="source")


class ScanRun(Base):
    """Record of a schema discovery and classification scan."""

    __tablename__ = "scan_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="RUNNING", nullable=False)
    schema_fingerprint: Mapped[str] = mapped_column(String(128), default="", nullable=False)

    source: Mapped["DataSource"] = relationship(back_populates="scan_runs")
    classifications: Mapped[list["ColumnClassification"]] = relationship(back_populates="scan_run")


class ColumnClassification(Base):
    """Proposed and admin-reviewed sensitivity classification for a target column."""

    __tablename__ = "column_classifications"
    __table_args__ = (
        UniqueConstraint(
            "scan_run_id",
            "source_id",
            "table_name",
            "column_name",
            name="uq_scan_source_table_col",
        ),
        Index("ix_col_class_source_scan", "source_id", "scan_run_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False
    )
    scan_run_id: Mapped[int | None] = mapped_column(
        ForeignKey("scan_runs.id", ondelete="SET NULL"), nullable=True
    )
    table_name: Mapped[str] = mapped_column(String(128), nullable=False)
    column_name: Mapped[str] = mapped_column(String(128), nullable=False)
    proposed_tag: Mapped[str] = mapped_column(String(50), nullable=False)
    approved_tag: Mapped[str | None] = mapped_column(String(50), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_status: Mapped[str] = mapped_column(String(30), default="PENDING", nullable=False)
    reviewed_by: Mapped[str | None] = mapped_column(String(100), nullable=True)

    source: Mapped["DataSource"] = relationship(back_populates="classifications")
    scan_run: Mapped["ScanRun | None"] = relationship(back_populates="classifications")


class MaskingPolicy(Base):
    """Role-based masking policy targeting a sensitivity tag or specific column."""

    __tablename__ = "masking_policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(
        ForeignKey("roles.id", ondelete="CASCADE"), nullable=False
    )
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)  # TAG | COLUMN
    target_value: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False)  # ALLOW | MASK | DENY
    method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    params_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    role: Mapped["Role"] = relationship(back_populates="policies")


class AuditEvent(Base):
    """Tamper-evident, raw-PII-free audit log entry."""

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    actor: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    roles_snapshot: Mapped[str] = mapped_column(String(255), nullable=False)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    query_fingerprint: Mapped[str] = mapped_column(String(128), nullable=False)
    tables_columns_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    decision: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    masking_actions_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
