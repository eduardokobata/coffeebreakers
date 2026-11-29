"""Partidas de minijogos.

Seleção de variação: reaproveita uma variação jogável que o aluno ainda não jogou;
se não houver, gera uma nova por código (seed determinística), autoverifica e
guarda para todos. O resultado do jogo atualiza o domínio com peso reduzido (fator
do BKT para minijogos); o "desafio final" é uma questão do banco curado que conta
normalmente.
"""

import random
import zlib
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.seletor import answer_feedback
from app.domain.answers import is_correct
from app.domain.bkt import EvidenceSource
from app.domain.minigames import GAMES, GameDef, TemplateError, find_game, level_for_mastery
from app.domain.node_state import NodeState
from app.domain.selector import TRUST_LABELS, TrustLevel, target_difficulty
from app.domain.weights import SkillTag
from app.errors import NotFound
from app.models import MinigameSession, MinigameVariant, Question, StudentProfile
from app.models.base import utcnow
from app.services import access, gamification_service, graph_service, learning, questions

GAME_SUCCESS = 0.7  # placar a partir do qual o resultado conta como "acerto" (com peso reduzido)
MAX_GENERATION_TRIES = 3


def game_xp(score: float) -> int:
    return 5 + round(15 * score)


def _game_dict(db: Session, g: GameDef) -> dict:
    lg = graph_service.load(db)
    return {
        "template_id": g.template_id, "mode": g.mode, "node_id": g.node_id,
        "title": g.impl.title, "mechanic": g.impl.mechanic, "mode_label": g.impl.modes[g.mode],
        "node_title": lg.nodes[g.node_id].title, "discipline": lg.graph.discipline_of(g.node_id),
    }


def catalog(db: Session, student_id: str) -> list[dict]:
    access.require_consent(db, student_id)
    evs = learning.evaluations(db, student_id)
    played = dict(db.execute(
        select(MinigameVariant.template_id + ":" + MinigameVariant.mode + ":" + MinigameVariant.node_id, func.count())
        .join(MinigameSession, MinigameSession.variant_id == MinigameVariant.id)
        .where(MinigameSession.student_id == student_id)
        .group_by(MinigameVariant.template_id, MinigameVariant.mode, MinigameVariant.node_id)
    ).all())
    return [
        {**_game_dict(db, g), "available": evs[g.node_id].state != NodeState.BLOQUEADO,
         "state": evs[g.node_id].state.value, "plays": played.get(f"{g.template_id}:{g.mode}:{g.node_id}", 0)}
        for g in GAMES
    ]


def generate_variant(db: Session, g: GameDef, level: int, trust: str, generated_by: str, index: int) -> MinigameVariant:
    seed = zlib.crc32(f"{g.template_id}:{g.mode}:{g.node_id}:{level}:{index}".encode()) & 0x7FFFFFFF  # cabe em INTEGER
    params = g.impl.generate(g.mode, level, random.Random(seed))
    problems = g.impl.validate(params)
    variant = MinigameVariant(
        template_id=g.template_id, mode=g.mode, node_id=g.node_id, level=level, seed=seed, params=params,
        status="rejeitado" if problems else "jogavel", problems="; ".join(problems) or None,
        trust=trust, generated_by=generated_by,
    )
    db.add(variant)
    db.flush()
    return variant


def _pick_variant(db: Session, student_id: str, g: GameDef, level: int) -> MinigameVariant:
    combo = (MinigameVariant.template_id == g.template_id, MinigameVariant.mode == g.mode,
             MinigameVariant.node_id == g.node_id)
    played = set(db.scalars(select(MinigameSession.variant_id).where(MinigameSession.student_id == student_id)).all())
    rows = db.scalars(
        select(MinigameVariant).where(*combo, MinigameVariant.level == level, MinigameVariant.status == "jogavel")
        .order_by(MinigameVariant.play_count, MinigameVariant.created_at)
    ).all()
    fresh = [v for v in rows if v.id not in played]
    if fresh:
        return fresh[0]
    existing = db.scalar(select(func.count()).select_from(MinigameVariant).where(*combo, MinigameVariant.level == level))
    for i in range(MAX_GENERATION_TRIES):
        variant = generate_variant(db, g, level, TrustLevel.GERADO_NAO_VALIDADO.value, "codigo", existing + i)
        if variant.status == "jogavel":
            return variant
    if rows:
        return rows[0]
    anything = db.scalars(select(MinigameVariant).where(*combo, MinigameVariant.status == "jogavel")).first()
    if anything is None:
        raise TemplateError("nenhuma variação jogável passou na autoverificação")
    return anything


def _session_dict(db: Session, session: MinigameSession, variant: MinigameVariant) -> dict:
    g = find_game(variant.template_id, variant.mode, variant.node_id)
    return {
        "session_id": session.id, "status": session.status, **_game_dict(db, g),
        "level": variant.level, "public": session.public, "guesses": session.guesses,
        "trust": variant.trust, "label": TRUST_LABELS[TrustLevel(variant.trust)],
    }


def start(db: Session, student_id: str, template_id: str, mode: str, node_id: str, at: datetime | None = None) -> dict:
    access.require_consent(db, student_id)
    gamification_service.enforce_limits(db, student_id)
    g = find_game(template_id, mode, node_id)
    evs = learning.evaluations(db, student_id)
    if evs[node_id].state == NodeState.BLOQUEADO:
        raise ValueError("este jogo abre quando a habilidade for liberada")
    level = level_for_mastery(learning.masteries(db, student_id)[node_id])
    variant = _pick_variant(db, student_id, g, level)
    variant.play_count += 1
    rng = random.Random(zlib.crc32(f"{student_id}:{variant.id}:{variant.play_count}".encode()))
    session = MinigameSession(student_id=student_id, variant_id=variant.id,
                              public=g.impl.public(variant.params, rng), guesses=[], started_at=at or utcnow())
    db.add(session)
    gamification_service.log(db, student_id, "minijogo", "iniciou", {"jogo": template_id, "modo": mode, "nivel": level}, at)
    db.commit()
    return _session_dict(db, session, variant)


def _own_session(db: Session, student_id: str, session_id: str) -> tuple[MinigameSession, MinigameVariant]:
    session = db.get(MinigameSession, session_id)
    if session is None or session.student_id != student_id:
        raise NotFound("partida não encontrada")
    return session, db.get(MinigameVariant, session.variant_id)


def guess(db: Session, student_id: str, session_id: str, text: str) -> dict:
    session, variant = _own_session(db, student_id, session_id)
    if variant.template_id != "palavra_secreta" or session.status != "jogando":
        raise ValueError("palpites só valem na palavra secreta em andamento")
    impl = find_game(variant.template_id, variant.mode, variant.node_id).impl
    if len(session.guesses) >= variant.params["max_attempts"]:
        raise ValueError("as tentativas acabaram")
    colors = impl.check_guess(variant.params, text)
    normalized = text.strip().lower()
    session.guesses = [*session.guesses, normalized]
    solved = all(c == "certo" for c in colors)
    db.commit()
    return {"guess": normalized, "colors": colors, "solved": solved,
            "attempts_left": variant.params["max_attempts"] - len(session.guesses)}


def finish(db: Session, student_id: str, session_id: str, submission: dict, at: datetime | None = None) -> dict:
    access.require_consent(db, student_id)
    session, variant = _own_session(db, student_id, session_id)
    if session.status != "jogando":
        raise ValueError("esta partida já terminou")
    g = find_game(variant.template_id, variant.mode, variant.node_id)
    if variant.template_id == "palavra_secreta":
        submission = {"guesses": session.guesses}
    result = g.impl.score(variant.params, session.public, submission)
    at = at or utcnow()
    # Velocidade e reflexos acrescentam ruído: o placar conta com peso reduzido no domínio.
    outcome = learning.record_tagged_answer(
        db, student_id, [SkillTag(g.node_id, 1)], result.score >= GAME_SUCCESS, "minijogo",
        response=f"placar {result.score:.2f}", at=at, source=EvidenceSource.MINIJOGO_RESULTADO,
    )
    xp = game_xp(result.score)
    profile = db.get(StudentProfile, student_id)
    profile.xp += xp
    m = outcome.mastery_after[g.node_id]
    challenge = questions.pick(db, student_id, g.node_id, target_difficulty(m))
    session.score = result.score
    session.result = {"items": result.items, "summary": result.summary}
    session.status = "desafio"
    session.finished_at = at
    session.challenge_question_id = challenge.id
    extra = gamification_service.after_activity(db, student_id, "minijogo", "concluiu",
                                                {"jogo": g.template_id, "placar": round(result.score, 2)}, at)
    db.commit()
    return {
        "score": result.score, "summary": result.summary, "items": result.items, "xp_gained": xp,
        "xp_total": profile.xp,
        "update": {"node_id": g.node_id, "before": round(outcome.mastery_before[g.node_id], 4), "after": round(m, 4)},
        "challenge": questions.question_dict(db, challenge),
        **extra,
    }


def challenge(db: Session, student_id: str, session_id: str, response: str, at: datetime | None = None) -> dict:
    """Desafio final: questão do banco curado que atualiza o domínio normalmente."""
    access.require_consent(db, student_id)
    session, variant = _own_session(db, student_id, session_id)
    if session.status != "desafio":
        raise ValueError("não há desafio pendente nesta partida")
    q = db.get(Question, session.challenge_question_id)
    correct = is_correct(q.kind, q.answer, response)
    before = learning.evaluations(db, student_id)
    outcome = learning.record_answer(db, student_id, q, correct, "minijogo", response, at)
    session.challenge_correct = correct
    session.status = "concluido"
    return answer_feedback(db, student_id, before, outcome, correct, q.answer, q.solution, None,
                           feature="minijogo", action="desafio", meta={"acertou": correct}, now=at)
