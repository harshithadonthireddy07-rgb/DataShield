"""Optional utility to copy local data/saffron_bank.db tables into a PostgreSQL database."""

import os
import sys

import pandas as pd
from sqlalchemy import create_engine, inspect


def main() -> None:
    """Load all 9 tables from data/saffron_bank.db into POSTGRES_LOADER_URL."""
    pg_url = os.getenv("POSTGRES_LOADER_URL") or os.getenv("POSTGRES_TARGET_DATABASE_URL")
    if not pg_url:
        print("Set POSTGRES_LOADER_URL (with write privileges) before running.", file=sys.stderr)
        sys.exit(1)

    sqlite_engine = create_engine("sqlite:///./data/saffron_bank.db")
    pg_engine = create_engine(pg_url)
    try:
        tables = sorted(inspect(sqlite_engine).get_table_names())
        for tbl in tables:
            df = pd.read_sql_table(tbl, sqlite_engine)
            df.to_sql(tbl, pg_engine, if_exists="replace", index=False, chunksize=5000)
            print(f"Loaded {tbl}: {len(df)} rows")
    finally:
        sqlite_engine.dispose()
        pg_engine.dispose()


if __name__ == "__main__":
    main()
