from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AnswerEvent, ContentFlag, GraphChangeProposal, Homework, MinigameSession, MinigameVariant, Question, SkillNode, User,
)
from app.seed.loader import load_accounts, load_graph_and_content, load_minigames
from app.seed.extras import load_extras
from app.seed.simulate import simulate_all
from app.services import graph_service


def is_seeded(db: Session) -> bool:
    return db.scalar(select(func.count()).select_from(User)) > 0


def seed_all(db: Session, simulate: bool = True) -> dict:
    graph_service.invalidate()
    synthetic = load_accounts(db)  # antes do conteúdo: itens validados referenciam a professora
    load_graph_and_content(db)
    load_minigames(db)
    db.commit()
    if simulate:
        simulate_all(db, synthetic)
        db.commit()
    load_extras(db, simulate)
    return {
        "nos": db.scalar(select(func.count()).select_from(SkillNode)),
        "questoes": db.scalar(select(func.count()).select_from(Question)),
        "usuarios": db.scalar(select(func.count()).select_from(User)),
        "respostas_simuladas": db.scalar(select(func.count()).select_from(AnswerEvent)),
        "variacoes_minijogos": db.scalar(select(func.count()).select_from(MinigameVariant)),
        "partidas_simuladas": db.scalar(select(func.count()).select_from(MinigameSession)),
        "tarefas": db.scalar(select(func.count()).select_from(Homework)),
        "sinalizacoes": db.scalar(select(func.count()).select_from(ContentFlag)),
        "propostas_de_vinculo": db.scalar(select(func.count()).select_from(GraphChangeProposal)),
    }
