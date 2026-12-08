from pathlib import Path
from typing import Dict

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import Engine

from app.core.database import Base


def migrate_sqlite_to_engine(sqlite_path: str, target_engine: Engine) -> Dict[str, int]:
    """
    Copy all tables from an existing local SQLite careerpilot.db into a target SQLAlchemy
    engine (such as PostgreSQL) when the target users table is currently empty.
    Preserves primary keys and resets PostgreSQL SERIAL sequences afterward.
    """
    db_file = Path(sqlite_path)
    if not db_file.exists() or not db_file.is_file() or db_file.stat().st_size == 0:
        return {}

    import app.models.models  # noqa: F401 - register all ORM tables on Base.metadata

    Base.metadata.create_all(bind=target_engine)
    src_engine = create_engine(f"sqlite:///{db_file.resolve()}", connect_args={"check_same_thread": False})
    copied_counts: Dict[str, int] = {}

    try:
        with src_engine.connect() as src_conn, target_engine.begin() as dst_conn:
            users_table = Base.metadata.tables["users"]
            existing_users = dst_conn.execute(select(func.count()).select_from(users_table)).scalar() or 0
            if existing_users > 0:
                return {"skipped_existing_users": int(existing_users)}

            for table in Base.metadata.sorted_tables:
                rows = [dict(row._mapping) for row in src_conn.execute(table.select())]
                if not rows:
                    copied_counts[table.name] = 0
                    continue
                if table.name == "jobs":
                    # Replace startup live-seeded jobs if needed or skip collisions cleanly
                    existing_jobs = dst_conn.execute(select(func.count()).select_from(table)).scalar() or 0
                    if existing_jobs > 0:
                        existing_ext = {
                            r[0] for r in dst_conn.execute(select(table.c.external_id)).fetchall()
                        }
                        rows = [r for r in rows if r.get("external_id") not in existing_ext]
                        if not rows:
                            copied_counts[table.name] = 0
                            continue
                dst_conn.execute(table.insert(), rows)
                copied_counts[table.name] = len(rows)

            if dst_conn.dialect.name == "postgresql":
                for table in Base.metadata.sorted_tables:
                    if "id" in table.c:
                        dst_conn.execute(
                            text(
                                f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
                                f"COALESCE((SELECT MAX(id) FROM {table.name}), 1), "
                                f"(SELECT MAX(id) IS NOT NULL FROM {table.name}))"
                            )
                        )
    finally:
        src_engine.dispose()

    return copied_counts
