import uuid
from datetime import datetime, timezone


def new_id() -> str:
    return uuid.uuid4().hex[:16]


def utcnow() -> datetime:
    # Naive UTC: compatível com SQLite e Postgres (TIMESTAMP WITHOUT TIME ZONE).
    return datetime.now(timezone.utc).replace(tzinfo=None)
