"""Atualização do banco de questões em bancos já semeados."""


def test_sync_questions_adds_only_missing_curated_questions(db_session):
    from sqlalchemy import func, select

    from app.models import Question
    from app.seed.loader import sync_questions
    total = db_session.scalar(select(func.count()).select_from(Question))
    assert sync_questions(db_session) == 0  # nada faltando: não mexe em nada
    db_session.delete(db_session.get(Question, "EF07MA18-q11"))
    db_session.commit()
    assert sync_questions(db_session) == 1
    assert db_session.scalar(select(func.count()).select_from(Question)) == total
    assert db_session.get(Question, "EF07MA18-q11").options
