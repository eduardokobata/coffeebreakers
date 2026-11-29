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
