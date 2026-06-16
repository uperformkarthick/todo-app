from sqlalchemy import text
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


def run_migrations():
    ensure_schema_version_table()
    current = get_current_version()

    migrations = [
        # 1: due_date column for todos
        (1, "ALTER TABLE todos ADD COLUMN due_date DATETIME"),
        # 2: priority column for todos
        (2, "ALTER TABLE todos ADD COLUMN priority VARCHAR(10) DEFAULT 'medium'"),
        # 3: category column for todos
        (3, "ALTER TABLE todos ADD COLUMN category VARCHAR(50)"),
        # 4: position column for todos
        (4, "ALTER TABLE todos ADD COLUMN position INTEGER DEFAULT 0"),
        # 5: parent_id for subtasks
        (5, "ALTER TABLE todos ADD COLUMN parent_id INTEGER REFERENCES todos(id)"),
        # 6: recurrence_type column
        (6, "ALTER TABLE todos ADD COLUMN recurrence_type VARCHAR(20)"),
        # 7: recurrence_next_date column
        (7, "ALTER TABLE todos ADD COLUMN recurrence_next_date DATETIME"),
        # 8: security_question for users
        (8, "ALTER TABLE users ADD COLUMN security_question VARCHAR(255)"),
        # 9: security_answer_hash for users
        (9, "ALTER TABLE users ADD COLUMN security_answer_hash VARCHAR(255)"),
    ]

    for version, sql in migrations:
        if version > current:
            with engine.connect() as conn:
                conn.execute(text(sql))
                conn.execute(text("INSERT INTO schema_version (version) VALUES (:v)"), {"v": version})
                conn.commit()
