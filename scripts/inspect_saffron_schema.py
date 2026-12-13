"""Read-only schema inspection script for the local Saffron Bank SQLite database."""

from sqlalchemy import inspect, text

from backend.app.db.target_engine import create_readonly_target_engine


def main() -> None:
    """Print table counts, row counts, and column definitions for saffron_bank.db."""
    engine = create_readonly_target_engine("sqlite:///./data/saffron_bank.db")
    try:
        inspector = inspect(engine)
        tables = sorted(inspector.get_table_names())
        print(f"Total tables: {len(tables)}")
        with engine.connect() as conn:
            for table in tables:
                row_count = conn.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar()
                cols = inspector.get_columns(table)
                print(f"\n[{table}] rows={row_count} cols={len(cols)}")
                for col in cols:
                    print(f"  - {col['name']} ({col['type']})")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
