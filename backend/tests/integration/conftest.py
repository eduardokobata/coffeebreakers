import os

import pytest
from fastapi.testclient import TestClient

from app import db as dbmod
from app.main import app
from app.seed.run import seed_all


# SQLite em memória por padrão (rápido); `make test-pg` roda a mesma suíte no Postgres.
TEST_DB = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")


def fresh_schema() -> None:
    dbmod.configure(TEST_DB)
    dbmod.drop_schema()
    dbmod.create_schema()


def _fresh_db(simulate: bool) -> None:
    fresh_schema()
    with dbmod.SessionLocal() as session:
        seed_all(session, simulate=simulate)


@pytest.fixture
def client() -> TestClient:
    """API com banco novo em memória e seed sem histórico (rápido)."""
    _fresh_db(simulate=False)
    return TestClient(app)


@pytest.fixture
def db_session(client):
    """Sessão no mesmo banco recém-semeado usado pelo cliente de teste."""
    with dbmod.SessionLocal() as session:
        yield session


class Api:
    def __init__(self, client: TestClient):
        self.client = client

    def login(self, email: str, password: str = "demo123") -> dict:
        res = self.client.post("/api/auth/login", json={"email": email, "password": password})
        assert res.status_code == 200, res.text
        return {"Authorization": f"Bearer {res.json()['token']}"}


@pytest.fixture
def api(client) -> Api:
    return Api(client)
