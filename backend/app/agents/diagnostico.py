"""Agente de diagnóstico persistido (código, sem LLM).

Envolve a máquina de estados do domínio: o estado é reconstruído por replay das
sondagens a partir do domínio registrado no início. Ao terminar, o mantenedor do
grafo reforça a camada pessoal e a seção de revisão fica disponível no fluxo de
estudo (não é uma prova separada).
"""

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import mantenedor
from app.config import get_settings
from app.domain.diagnosis import Diagnosis, DiagnosisConfig
from app.models import DiagnosisSession
from app.models.base import utcnow
from app.services import graph_service, learning

ACTIVE = ("investigando", "revisao")
# Não reabrir diagnóstico do mesmo nó logo em seguida (evita que pareça uma prova).
COOLDOWN = timedelta(minutes=30)
# Um passo da revisão termina com um acerto ou depois de 2 tentativas.
MAX_STEP_ATTEMPTS = 2


def config() -> DiagnosisConfig:
    s = get_settings()
    return DiagnosisConfig(max_questions=s.diag_max_questions, max_depth=s.diag_max_depth)


def active(db: Session, student_id: str) -> DiagnosisSession | None:
    return db.scalar(
        select(DiagnosisSession)
        .where(DiagnosisSession.student_id == student_id, DiagnosisSession.status.in_(ACTIVE))
        .order_by(DiagnosisSession.created_at.desc())
    )


def recently_diagnosed(db: Session, student_id: str, node_id: str, now: datetime) -> bool:
    last = db.scalar(
        select(DiagnosisSession.created_at)
        .where(DiagnosisSession.student_id == student_id, DiagnosisSession.target_node_id == node_id)
        .order_by(DiagnosisSession.created_at.desc())
    )
    return last is not None and now - last < COOLDOWN


def rebuild(db: Session, session: DiagnosisSession) -> Diagnosis:
    lg = graph_service.load(db)
    weights = {(a, b): w for a, b, w in session.state.get("edge_weights", [])}
    diag = Diagnosis(lg.graph, session.target_node_id, session.state["masteries"], config(), weights)
    for node_id, correct, mastery_after in session.probes:
        assert diag.next_probe() == node_id, "replay do diagnóstico divergiu"
        diag.record(node_id, correct, mastery_after)
    return diag


def start(db: Session, student_id: str, target: str, trigger: str, at: datetime | None = None) -> DiagnosisSession:
    weights = mantenedor.edge_weights(db, student_id)
    session = DiagnosisSession(
        student_id=student_id, target_node_id=target, trigger=trigger, created_at=at or utcnow(),
        state={"masteries": learning.masteries(db, student_id),
               "edge_weights": [[a, b, w] for (a, b), w in weights.items()]},
        probes=[], skipped=[], gaps=[], review=[],
    )
    db.add(session)
    db.flush()
    advance(db, session, at)
    return session


def next_probe(db: Session, session: DiagnosisSession) -> str | None:
    if session.status != "investigando":
        return None
    return rebuild(db, session).next_probe()


def record_probe(db: Session, session: DiagnosisSession, node_id: str, correct: bool, mastery_after: float | None,
                 at: datetime | None = None) -> None:
    diag = rebuild(db, session)
    if diag.next_probe() != node_id:
        raise ValueError(f"{node_id} não é a sondagem atual do diagnóstico")
    diag.record(node_id, correct, mastery_after)
    session.probes = [*session.probes, [node_id, correct, mastery_after]]
    advance(db, session, at, diag)


def advance(db: Session, session: DiagnosisSession, at: datetime | None = None, diag: Diagnosis | None = None) -> None:
    """Se não há mais sondagens, fecha a investigação e abre a seção de revisão."""
    diag = diag or rebuild(db, session)
    if session.status != "investigando" or diag.next_probe() is not None:
        return
    result = diag.result()
    session.skipped = result.skipped
    session.gaps = result.gaps
    mantenedor.reinforce(db, session.student_id, result.gap_edges)
    if not result.gaps and not result.probes:
        # Nada a investigar (pré-requisitos dominados ou nó raiz): sem seção de revisão.
        session.status = "concluido"
        session.finished_at = at or utcnow()
        return
    session.review = [{"node_id": s.node_id, "kind": s.kind, "done": False, "attempts": 0} for s in result.review]
    session.status = "revisao"


def current_step(session: DiagnosisSession) -> tuple[int, dict] | None:
    if session.status != "revisao":
        return None
    for i, step in enumerate(session.review):
        if not step["done"]:
            return i, step
    return None


def record_review(db: Session, session: DiagnosisSession, node_id: str, correct: bool, at: datetime | None = None) -> dict:
    pos = current_step(session)
    if pos is None or pos[1]["node_id"] != node_id:
        raise ValueError("esta não é a etapa atual da revisão")
    i, step = pos
    step = {**step, "attempts": step["attempts"] + 1}
    step["done"] = correct or step["attempts"] >= MAX_STEP_ATTEMPTS
    session.review = [*session.review[:i], step, *session.review[i + 1:]]
    if current_step(session) is None:
        session.status = "concluido"
        session.finished_at = at or utcnow()
    return step


def summary(db: Session, session: DiagnosisSession) -> dict:
    lg = graph_service.load(db)
    title = lambda n: lg.nodes[n].title  # noqa: E731
    pos = current_step(session)
    return {
        "id": session.id,
        "status": session.status,
        "target": {"id": session.target_node_id, "title": title(session.target_node_id),
                   "chapter": lg.graph.chapter_of(session.target_node_id).title},
        "gaps": [{"id": n, "title": title(n), "chapter": lg.graph.chapter_of(n).title} for n in session.gaps],
        "skipped": session.skipped,
        "probes_done": len(session.probes),
        "max_questions": config().max_questions,
        "steps": [{**s, "title": title(s["node_id"]), "chapter": lg.graph.chapter_of(s["node_id"]).title}
                  for s in session.review],
        "current_step": pos[0] if pos else None,
    }
