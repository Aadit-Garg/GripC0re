from sqlalchemy import event, inspect, text
from sqlmodel import Session, SQLModel, create_engine

import config


def _make_engine(url: str):
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    eng = create_engine(url, echo=config.SQL_ECHO, connect_args=connect_args)

    if url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return eng


engine = _make_engine(config.DATABASE_URL)


def _apply_additive_migrations(target_engine) -> None:
    """Non-destructively add new columns to pre-existing SQLite tables."""
    inspector = inspect(target_engine)
    existing_tables = set(inspector.get_table_names())

    additions: dict[str, list[tuple[str, str]]] = {
        "user": [
            ("role", "VARCHAR DEFAULT 'member'"),
            ("is_active", "BOOLEAN DEFAULT 1"),
            ("is_suspended", "BOOLEAN DEFAULT 0"),
            ("email_verified", "BOOLEAN DEFAULT 0"),
            ("created_at", "DATETIME"),
            ("last_login_at", "DATETIME"),
        ],
        "engineeringproblem": [
            ("author_user_id", "INTEGER"),
        ],
        "researchreference": [
            ("submitted_by_user_id", "INTEGER"),
        ],
        "feeditem": [
            ("problem_id", "INTEGER"),
            ("author_user_id", "INTEGER"),
            ("domain", "VARCHAR DEFAULT 'General'"),
            ("epistemic_status", "VARCHAR DEFAULT 'interpretation'"),
            ("effort_tag", "VARCHAR"),
            ("created_at", "DATETIME"),
        ],
        "tray": [
            ("description", "VARCHAR DEFAULT ''"),
            ("created_at", "DATETIME"),
        ],
        "userprofile": [
            ("preferred_scope", "VARCHAR"),
            ("goal", "VARCHAR DEFAULT ''"),
            ("onboarding_completed", "BOOLEAN DEFAULT 0"),
        ],
    }

    with target_engine.begin() as conn:
        for table_name, cols in additions.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_type in cols:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"))


def create_db_and_tables(target_engine=None) -> None:
    eng = target_engine or engine
    SQLModel.metadata.create_all(eng)
    if str(eng.url).startswith("sqlite"):
        _apply_additive_migrations(eng)


def get_session():
    with Session(engine) as session:
        yield session
