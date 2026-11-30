from sqlalchemy import create_engine, inspect, text

from app import db


def test_migrate_schema_upgrades_an_existing_whatsapp_event_table(tmp_path):
    url = f"sqlite:///{tmp_path / 'existing.sqlite3'}"
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE whatsapp_outbound_messages "
            "(id VARCHAR(32) PRIMARY KEY, recipient_jid VARCHAR(120), template VARCHAR(48), status VARCHAR(24), created_at TIMESTAMP)"
        ))
        connection.execute(text(
            "CREATE TABLE whatsapp_pairing_tokens "
            "(id VARCHAR(32) PRIMARY KEY, student_id VARCHAR(32), token_hash VARCHAR(64), created_at TIMESTAMP, expires_at TIMESTAMP)"
        ))

    previous_url = str(db.engine.url)
    try:
        db.configure(url)
        db.migrate_schema()
        inspector = inspect(db.engine)
        assert "error" in {item["name"] for item in inspector.get_columns("whatsapp_outbound_messages")}
        assert "guardian_id" in {item["name"] for item in inspector.get_columns("whatsapp_pairing_tokens")}
        with db.engine.connect() as connection:
            assert connection.execute(text("SELECT version FROM schema_migrations")).scalar() == "20261129_01_whatsapp_metadata"
    finally:
        db.configure(previous_url)


def test_migrate_schema_turns_former_reviewers_into_teachers(tmp_path):
    url = f"sqlite:///{tmp_path / 'reviewer.sqlite3'}"
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE users (id VARCHAR(32) PRIMARY KEY, email VARCHAR(200), name VARCHAR(200), "
            "role VARCHAR(20), password_hash VARCHAR(200), school_id VARCHAR(32), created_at TIMESTAMP)"
        ))
        connection.execute(text("INSERT INTO users (id, email, name, role, password_hash) "
                                "VALUES ('r1', 'r@x.demo', 'Revisor', 'revisor', 'x$y')"))
    previous_url = str(db.engine.url)
    try:
        db.configure(url)
        db.migrate_schema()
        with db.engine.connect() as connection:
            assert connection.execute(text("SELECT role FROM users WHERE id = 'r1'")).scalar() == "professor"
    finally:
        db.configure(previous_url)


def test_migrate_schema_turns_emoji_avatars_into_marco_classic(tmp_path):
    url = f"sqlite:///{tmp_path / 'avatars.sqlite3'}"
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE student_profiles (user_id VARCHAR(32) PRIMARY KEY, guardian_id VARCHAR(32), grade INTEGER, "
            "placement_status VARCHAR(20), xp INTEGER, avatar VARCHAR(16))"
        ))
        connection.execute(text("INSERT INTO student_profiles VALUES ('a1', 'g', 6, 'pendente', 0, '🦉')"))
        connection.execute(text("INSERT INTO student_profiles VALUES ('a2', 'g', 6, 'pendente', 900, 'astronauta-f')"))
    previous_url = str(db.engine.url)
    try:
        db.configure(url)
        db.migrate_schema()
        with db.engine.connect() as connection:
            rows = dict(connection.execute(text("SELECT user_id, avatar FROM student_profiles")).all())
        assert rows == {"a1": "classico-p", "a2": "astronauta-f"}
    finally:
        db.configure(previous_url)


def test_migrate_schema_lifts_the_old_20_student_limit(tmp_path):
    url = f"sqlite:///{tmp_path / 'classes.sqlite3'}"
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE classes (id VARCHAR(32) PRIMARY KEY, school_id VARCHAR(32), name VARCHAR(100), "
            "grade INTEGER, teacher_id VARCHAR(32), max_size INTEGER)"
        ))
        connection.execute(text("INSERT INTO classes VALUES ('t1', 'e', '6º A', 6, NULL, 20)"))
    previous_url = str(db.engine.url)
    try:
        db.configure(url)
        db.migrate_schema()
        with db.engine.connect() as connection:
            assert connection.execute(text("SELECT max_size FROM classes")).scalar() == 150
    finally:
        db.configure(previous_url)


def test_migrate_schema_adds_birth_date_and_fills_only_demo_accounts(tmp_path):
    url = f"sqlite:///{tmp_path / 'birth.sqlite3'}"
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE users (id VARCHAR(32) PRIMARY KEY, email VARCHAR(200), name VARCHAR(200), "
            "role VARCHAR(20), password_hash VARCHAR(200), school_id VARCHAR(32), created_at TIMESTAMP)"
        ))
        connection.execute(text("INSERT INTO users (id, email, name, role, password_hash) VALUES "
                                "('prof-ana', 'prof.ana@escola.demo', 'Ana', 'professor', 'x$y'), "
                                "('u-real', 'pessoa@exemplo.com', 'Pessoa', 'responsavel', 'x$y')"))
    previous_url = str(db.engine.url)
    try:
        db.configure(url)
        db.migrate_schema()
        with db.engine.connect() as connection:
            rows = dict(connection.execute(text("SELECT id, birth_date FROM users")).all())
        assert rows["prof-ana"] is not None  # conta demo ganha a data fictícia do seed
        assert rows["u-real"] is None  # conta real antiga não recebe data inventada
    finally:
        db.configure(previous_url)
