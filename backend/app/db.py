from collections.abc import Iterator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        kwargs = {"connect_args": {"check_same_thread": False}}
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool
        engine = create_engine(url, **kwargs)

        @event.listens_for(engine, "connect")
        def _enable_fks(dbapi_conn, _):  # SQLite não verifica chaves estrangeiras por padrão
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

        return engine
    return create_engine(url, pool_pre_ping=True)


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def configure(url: str) -> None:
    """Troca o banco (usado nos testes)."""
    global engine
    engine.dispose()
    engine = make_engine(url)
    SessionLocal.configure(bind=engine)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_schema() -> None:
    import app.models  # noqa: F401  registra as tabelas

    Base.metadata.create_all(engine)


def _add_column_if_missing(connection, table: str, column: str, definition: str) -> None:
    if table not in inspect(connection).get_table_names():
        return
    columns = {item["name"] for item in inspect(connection).get_columns(table)}
    if column not in columns:
        connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {definition}"))


def migrate_schema() -> None:
    """Atualiza bancos existentes sem apagar dados."""
    create_schema()
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(version VARCHAR(64) PRIMARY KEY, applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        ))
        applied = {row[0] for row in connection.execute(text("SELECT version FROM schema_migrations"))}
        if "20261129_01_whatsapp_metadata" not in applied:
            _add_column_if_missing(connection, "whatsapp_pairing_tokens", "guardian_id", "VARCHAR(32)")
            _add_column_if_missing(connection, "whatsapp_outbound_messages", "error", "VARCHAR(255)")
            connection.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": "20261129_01_whatsapp_metadata"},
            )
        if "20261129_03_revisor_para_professor" not in applied:
            # O revisor deixou de existir: as atribuições (revisão de conteúdo, métricas) são do professor.
            if "users" in inspect(connection).get_table_names():
                connection.execute(text("UPDATE users SET role = 'professor' WHERE role = 'revisor'"))
            connection.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": "20261129_03_revisor_para_professor"},
            )
        if "20261130_02_turmas_sem_limite_de_20" not in applied:
            # O limite de 20 alunos por turma saiu; turmas antigas passam ao teto técnico de 150.
            if "classes" in inspect(connection).get_table_names():
                connection.execute(text("UPDATE classes SET max_size = 150 WHERE max_size < 150"))
            connection.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": "20261130_02_turmas_sem_limite_de_20"},
            )
        if "20261130_01_skins_do_marco" not in applied:
            # Avatares antigos (emojis) viram o Marcobô Clássico; a foto passa a ser sempre uma skin.
            if "student_profiles" in inspect(connection).get_table_names():
                connection.execute(text(
                    "UPDATE student_profiles SET avatar = 'classico-p' "
                    "WHERE avatar IS NULL OR (avatar NOT LIKE '%-p' AND avatar NOT LIKE '%-f')"
                ))
            connection.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": "20261130_01_skins_do_marco"},
            )
        if "20261129_02_whatsapp_game_state" not in applied:
            _add_column_if_missing(connection, "whatsapp_conversations", "minigame_session_id", "VARCHAR(32)")
            _add_column_if_missing(connection, "whatsapp_conversations", "game_state", "JSON")
            connection.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": "20261129_02_whatsapp_game_state"},
            )


def drop_schema() -> None:
    import app.models  # noqa: F401

    Base.metadata.drop_all(engine)
