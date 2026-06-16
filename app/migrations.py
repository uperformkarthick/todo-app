from sqlalchemy import text, inspect
from app.database import engine


def ensure_schema_version_table():
    with engine.connect() as conn:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)"
        ))
        conn.commit()


def get_current_version():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT MAX(version) FROM schema_version"))
        row = result.fetchone()
        return row[0] if row[0] is not None else 0


def set_version(version: int):
    with engine.connect() as conn:
        conn.execute(text("INSERT INTO schema_version (version) VALUES (:v)"), {"v": version})
        conn.commit()


def _has_column(table_name: str, column_name: str) -> bool:
    insp = inspect(engine)
    columns = [c["name"] for c in insp.get_columns(table_name)]
    return column_name in columns


def run_migrations():
    engine.dispose()
    ensure_schema_version_table()
    current = get_current_version()

    MIGRATION_COUNT = 9

    if current == 0:
        try:
            if _has_column("users", "security_answer_hash"):
                for v in range(1, MIGRATION_COUNT + 1):
                    set_version(v)
                return
        except Exception:
            pass

    migrations = [
        (1, "ALTER TABLE todos ADD COLUMN due_date DATETIME"),
        (2, "ALTER TABLE todos ADD COLUMN priority VARCHAR(10) DEFAULT 'medium'"),
        (3, "ALTER TABLE todos ADD COLUMN category VARCHAR(50)"),
        (4, "ALTER TABLE todos ADD COLUMN position INTEGER DEFAULT 0"),
        (5, "ALTER TABLE todos ADD COLUMN parent_id INTEGER REFERENCES todos(id)"),
        (6, "ALTER TABLE todos ADD COLUMN recurrence_type VARCHAR(20)"),
        (7, "ALTER TABLE todos ADD COLUMN recurrence_next_date DATETIME"),
        (8, "ALTER TABLE users ADD COLUMN security_question VARCHAR(255)"),
        (9, "ALTER TABLE users ADD COLUMN security_answer_hash VARCHAR(255)"),
    ]

    for version, sql in migrations:
        if version > current:
            with engine.connect() as conn:
                conn.execute(text(sql))
                conn.execute(text("INSERT INTO schema_version (version) VALUES (:v)"), {"v": version})
                conn.commit()
