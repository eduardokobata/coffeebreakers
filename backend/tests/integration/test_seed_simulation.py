"""O histórico simulado precisa ser coerente com as regras (usa os serviços reais)."""

import pytest
from sqlalchemy import func, select

from app import db as dbmod
from app.models import AnswerEvent, DiagnosisSession, MasterySnapshot, StudentNodeState, StudentProfile
from app.seed.run import seed_all
from tests.integration.conftest import fresh_schema


@pytest.fixture(scope="module")
def seeded():
    fresh_schema()
    with dbmod.SessionLocal() as session:
        seed_all(session, simulate=True)
        yield session


def count(db, model, *where):
    return db.scalar(select(func.count()).select_from(model).where(*where))


def test_simulated_students_have_history(seeded):
    simulated = seeded.scalars(select(StudentProfile).where(StudentProfile.placement_status == "concluido")).all()
    assert len(simulated) == 19  # 17 das turmas + Lucas + Rafael
    for p in simulated:
        assert count(seeded, AnswerEvent, AnswerEvent.student_id == p.user_id, AnswerEvent.context == "estudo") > 0
        assert count(seeded, MasterySnapshot, MasterySnapshot.student_id == p.user_id) > 0


def test_students_without_history(seeded):
    for sid in ("aluno-bia", "aluno-pedro"):
        assert count(seeded, AnswerEvent, AnswerEvent.student_id == sid) == 0
    assert count(seeded, StudentNodeState, StudentNodeState.student_id == "aluno-pedro") == 0


def test_lucas_has_open_review_climbing_back_to_equations(seeded):
    session = seeded.scalar(
        select(DiagnosisSession).where(DiagnosisSession.student_id == "aluno-lucas", DiagnosisSession.status == "revisao")
    )
    assert session is not None
    assert session.target_node_id == "EF07MA18"
    assert session.review[-1] == {"node_id": "EF07MA18", "kind": "retorno", "done": False, "attempts": 0}
    # a lacuna encontrada está em frações (outro capítulo), não em álgebra
    assert set(session.gaps) & {"EF06MA07", "EF06MA10"}


def test_masteries_are_probabilities(seeded):
    values = seeded.scalars(select(StudentNodeState.mastery)).all()
    assert values and all(0 < v < 1 for v in values)

