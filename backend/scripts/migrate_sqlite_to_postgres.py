"""Migrate existing local SQLite data (backend/careerpilot.db) into PostgreSQL."""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine

from app.services.db_migration import migrate_sqlite_to_engine


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate AI CareerPilot SQLite DB to PostgreSQL")
    parser.add_argument(
        "--sqlite",
        default=str(Path(__file__).resolve().parents[1] / "careerpilot.db"),
        help="Path to source SQLite .db file",
    )
    parser.add_argument(
        "--postgres-url",
        default=os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://careerpilot:careerpilot_dev_password@localhost:5432/careerpilot",
        ),
        help="Target PostgreSQL SQLAlchemy URL",
    )
    args = parser.parse_args()
    target = create_engine(args.postgres_url, pool_pre_ping=True)
    try:
        summary = migrate_sqlite_to_engine(args.sqlite, target)
        print("Migration result:", summary)
    finally:
        target.dispose()


if __name__ == "__main__":
    main()
