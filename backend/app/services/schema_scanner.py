"""Read-only schema scanner with bounded sampling and deterministic fingerprinting."""

import hashlib
import json
from dataclasses import dataclass

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from backend.app.db.target_engine import create_readonly_target_engine

DEFAULT_SAMPLE_LIMIT = 25


@dataclass(frozen=True)
class ColumnSchemaSample:
    """Metadata and bounded non-null sample values for a single column."""

    table_name: str
    column_name: str
    data_type: str
    sample_values: list[str]


@dataclass(frozen=True)
class SchemaScanOutput:
    """Complete output of a bounded read-only schema scan."""

    dialect: str
    schema_fingerprint: str
    table_count: int
    columns: list[ColumnSchemaSample]


def compute_schema_fingerprint(schema_items: list[tuple[str, str, str]]) -> str:
    """Compute a deterministic SHA-256 fingerprint of (table, column, type) tuples."""
    normalized = sorted(schema_items, key=lambda item: (item[0].lower(), item[1].lower()))
    payload = json.dumps(normalized, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _quote_ident(identifier: str, dialect: str) -> str:
    """Safely quote a table or column identifier for the target dialect."""
    escaped = identifier.replace('"', '""')
    if dialect == "mysql":
        escaped = identifier.replace("`", "``")
        return f"`{escaped}`"
    return f'"{escaped}"'


def scan_target_schema(
    database_url: str,
    sample_limit: int = DEFAULT_SAMPLE_LIMIT,
) -> SchemaScanOutput:
    """Enumerate tables/columns/types and fetch bounded sample rows without full-table scans."""
    engine: Engine = create_readonly_target_engine(database_url)
    try:
        dialect = engine.dialect.name
        inspector = inspect(engine)
        tables = sorted(inspector.get_table_names())

        schema_tuples: list[tuple[str, str, str]] = []
        columns_meta: list[tuple[str, str, str]] = []
        table_samples: dict[str, list[dict[str, str]]] = {}

        with engine.connect() as conn:
            for table in tables:
                cols = inspector.get_columns(table)
                col_names = [col["name"] for col in cols]
                for col in cols:
                    col_type = str(col["type"])
                    schema_tuples.append((table, col["name"], col_type))
                    columns_meta.append((table, col["name"], col_type))

                if not col_names:
                    table_samples[table] = []
                    continue

                quoted_table = _quote_ident(table, dialect)
                quoted_cols = ", ".join(_quote_ident(name, dialect) for name in col_names)
                stmt = text(f"SELECT {quoted_cols} FROM {quoted_table} LIMIT :limit")
                rows = conn.execute(stmt, {"limit": sample_limit}).mappings().all()
                table_samples[table] = [
                    {k: str(v) for k, v in row.items() if v is not None} for row in rows
                ]

        results: list[ColumnSchemaSample] = []
        for table, col_name, col_type in columns_meta:
            samples = [
                row[col_name]
                for row in table_samples.get(table, [])
                if col_name in row and row[col_name] != ""
            ]
            results.append(
                ColumnSchemaSample(
                    table_name=table,
                    column_name=col_name,
                    data_type=col_type,
                    sample_values=samples[:sample_limit],
                )
            )

        return SchemaScanOutput(
            dialect=dialect,
            schema_fingerprint=compute_schema_fingerprint(schema_tuples),
            table_count=len(tables),
            columns=results,
        )
    finally:
        engine.dispose()
