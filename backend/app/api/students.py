from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents import diagnostico
from app.api.serializers import student_summary
from app.auth import current_user
from app.db import get_db
from app.domain.gamification import chapter_rank, player_level
from app.domain.selector import next_node_to_study
from app.models import StudentProfile, User
from app.services import access, gamification_service, graph_service, learning

router = APIRouter(prefix="/api/alunos", tags=["progresso do aluno"])


@router.get("/{student_id}/progresso")
def progress(student_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Camada pessoal do aluno sobre o grafo: domínio e estado de cada nó, domínio por capítulo."""
    access.ensure_can_view(db, user, student_id)
    access.require_consent(db, student_id)
    lg = graph_service.load(db)
    states = learning.load_states(db, student_id)
    evs = learning.evaluations(db, student_id)
    masteries = learning.masteries(db, student_id)
    nodes = {
        n: {
            "mastery": round(masteries[n], 4),
            "state": evs[n].state.value,
            "provisional": evs[n].provisional,
            "confidence": states[n].confidence if n in states else "normal",
            "attempts": states[n].attempts if n in states else 0,
        }
        for n in lg.graph.nodes
    }
    chapters = [
        {"id": ch_id, "title": lg.graph.chapters[ch_id].title, "discipline": lg.graph.chapters[ch_id].discipline,
         "mastery": round(value, 4)}
        for ch_id, value in learning.chapter_masteries(db, student_id).items()
    ]
    return {"student_id": student_id, "nodes": nodes, "chapters": chapters}


@router.get("/{student_id}/painel")
def dashboard(student_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Resumo para o painel: barra de habilidades estilo RPG e radar por capítulo, XP, revisão aberta."""
    access.ensure_can_view(db, user, student_id)
    access.require_consent(db, student_id)
    lg = graph_service.load(db)
    profile = db.get(StudentProfile, student_id)
    evs = learning.evaluations(db, student_id)
    chapters = []
    for ch_id, value in learning.chapter_masteries(db, student_id).items():
        ch = lg.graph.chapters[ch_id]
        rank = chapter_rank(value)
        chapters.append({
            "id": ch_id, "title": ch.title, "discipline": ch.discipline, "order": ch.order,
            "mastery": round(value, 4),
            "rank": {"level": rank.level, "title": rank.title, "progress": rank.progress},
        })
    chapters.sort(key=lambda c: (c["discipline"] != "matematica", c["order"]))
    states = {
        d: dict(Counter(evs[n].state.value for n in lg.graph.nodes_in(d))) for d in lg.graph.disciplines()
    }
    session = diagnostico.active(db, student_id)
    nxt = next_node_to_study(lg.graph, evs)
    level = player_level(profile.xp)
    return {
        "student": student_summary(db, profile),
        "avatar": profile.avatar,
        "streak": gamification_service.streak(db, student_id),
        "level": {"level": level.level, "xp_in_level": level.xp_in_level, "xp_to_next": level.xp_to_next},
        "chapters": chapters,
        "states": states,
        "review": diagnostico.summary(db, session) if session else None,
        "next_node": {"id": nxt, "title": lg.nodes[nxt].title, "chapter": lg.graph.chapter_of(nxt).title} if nxt else None,
    }
