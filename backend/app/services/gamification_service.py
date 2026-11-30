"""Gamificação persistida: sequência diária, conquistas, avatares, eventos de uso e limites."""

from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain import gamification as gm
from app.domain.node_state import is_completed
from app.errors import UsageLimitReached
from app.models import AnswerEvent, DiagnosisSession, EngagementEvent, MinigameSession, StudentBadge, StudentProfile
from app.models.base import utcnow
from app.services import learning

# Dias contados no fuso de Brasília (a PoC não guarda fuso por aluno).
TZ_OFFSET = timedelta(hours=-3)
SESSION_GAP = timedelta(minutes=10)


def local_date(dt: datetime) -> date:
    return (dt + TZ_OFFSET).date()


def activity_times(db: Session, student_id: str, since: datetime | None = None) -> list[datetime]:
    q1 = select(AnswerEvent.answered_at).where(AnswerEvent.student_id == student_id)
    q2 = select(MinigameSession.started_at).where(MinigameSession.student_id == student_id)
    if since:
        q1 = q1.where(AnswerEvent.answered_at >= since)
        q2 = q2.where(MinigameSession.started_at >= since)
    return sorted([*db.scalars(q1).all(), *db.scalars(q2).all()])


def streak(db: Session, student_id: str, now: datetime | None = None) -> int:
    now = now or utcnow()
    days = {local_date(t) for t in activity_times(db, student_id, now - timedelta(days=60)) if t <= now}
    return gm.compute_streak(days, local_date(now))


def stats(db: Session, student_id: str, now: datetime | None = None) -> gm.Stats:
    profile = db.get(StudentProfile, student_id)
    answers = db.execute(
        select(AnswerEvent.context, AnswerEvent.correct)
        .where(AnswerEvent.student_id == student_id, AnswerEvent.context != "nivelamento")
    ).all()
    evs = learning.evaluations(db, student_id) if profile.placement_status == "concluido" else {}
    reviews = db.scalars(
        select(DiagnosisSession).where(DiagnosisSession.student_id == student_id, DiagnosisSession.status == "concluido")
    ).all()
    games = db.scalars(
        select(MinigameSession.id).where(MinigameSession.student_id == student_id, MinigameSession.status != "jogando")
    ).all()
    return gm.Stats(
        answers=len(answers),
        nodes_completed=sum(1 for ev in evs.values() if is_completed(ev.state)),
        reviews_completed=sum(1 for r in reviews if r.review),
        games_finished=len(games),
        streak=streak(db, student_id, now),
        level=gm.player_level(profile.xp).level,
        placement_done=profile.placement_status == "concluido",
        correct=sum(1 for _, ok in answers if ok),
        homework_answers=sum(1 for ctx, _ in answers if ctx == "tarefa"),
        chispas=profile.xp,
    )


def log(db: Session, student_id: str, feature: str, action: str, meta: dict | None = None,
        at: datetime | None = None) -> None:
    db.add(EngagementEvent(student_id=student_id, feature=feature, action=action, meta=meta or {}, at=at or utcnow()))


def award(db: Session, student_id: str, at: datetime | None = None) -> list[dict]:
    """Registra as conquistas recém-alcançadas e devolve as novas."""
    earned = gm.earned_badges(stats(db, student_id, at))
    have = set(db.scalars(select(StudentBadge.badge_id).where(StudentBadge.student_id == student_id)).all())
    new = []
    for b in gm.BADGES:
        if b.id in earned and b.id not in have:
            db.add(StudentBadge(student_id=student_id, badge_id=b.id, earned_at=at or utcnow()))
            log(db, student_id, "desbloqueio", b.id, at=at)
            new.append({"id": b.id, "title": b.title, "icon": b.icon, "description": b.description})
    return new


def _streak_logged_on(db: Session, student_id: str, day: date, at: datetime) -> bool:
    rows = db.scalars(
        select(EngagementEvent.at).where(
            EngagementEvent.student_id == student_id, EngagementEvent.feature == "sequencia",
            EngagementEvent.at >= at - timedelta(days=1), EngagementEvent.at <= at,
        )
    ).all()
    return any(local_date(t) == day for t in rows)


def after_activity(db: Session, student_id: str, feature: str, action: str, meta: dict | None = None,
                   at: datetime | None = None) -> dict:
    at = at or utcnow()
    db.flush()
    log(db, student_id, feature, action, meta, at)
    current = streak(db, student_id, at)
    if current >= 2 and not _streak_logged_on(db, student_id, local_date(at), at):
        log(db, student_id, "sequencia", "continuou", {"dias": current}, at)  # uma vez por dia
    new = award(db, student_id, at)
    return {"new_badges": new, "streak": current}


def achievements(db: Session, student_id: str) -> dict:
    s = stats(db, student_id)
    earned_at = {
        b.badge_id: b.earned_at
        for b in db.scalars(select(StudentBadge).where(StudentBadge.student_id == student_id)).all()
    }
    badges = [{**b, "earned": b["id"] in earned_at, "earned_at": earned_at.get(b["id"])} for b in gm.badge_progress(s)]
    profile = db.get(StudentProfile, student_id)
    level = gm.player_level(profile.xp)
    return {
        "streak": s.streak,
        "xp": profile.xp,
        "level": {"level": level.level, "xp_in_level": level.xp_in_level, "xp_to_next": level.xp_to_next},
        "badges": badges,
        "avatar": profile.avatar,
        "skins": [
            {"id": sk.id, "name": sk.name, "chispas": sk.chispas, "level": gm.level_for_chispas(sk.chispas),
             "unlocked": gm.skin_unlocked(sk, profile.xp), "missing": max(0, sk.chispas - profile.xp)}
            for sk in gm.SKINS
        ],
    }


def set_avatar(db: Session, student_id: str, avatar: str) -> dict:
    """A foto de perfil só pode ser o Marcobô com uma skin já liberada por Chispas."""
    parsed = gm.parse_avatar(avatar.strip())
    if parsed is None:
        raise ValueError("a foto de perfil só pode ser o Marcobô com uma das skins; não é possível enviar fotos")
    skin, _ = parsed
    profile = db.get(StudentProfile, student_id)
    if not gm.skin_unlocked(skin, profile.xp):
        raise ValueError(
            f"{skin.name} ainda está bloqueada: faltam {skin.chispas - profile.xp} Chispas. "
            "A única forma de ganhar mais skins é fazendo as tarefas e ganhando mais Chispas"
        )
    profile.avatar = avatar.strip()
    log(db, student_id, "avatar", "trocou", {"avatar": profile.avatar})
    db.commit()
    return achievements(db, student_id)


def limits(db: Session, student_id: str, now: datetime | None = None) -> gm.LimitsStatus:
    now = now or utcnow()
    s = get_settings()
    times = [t for t in activity_times(db, student_id, now - timedelta(days=1)) if local_date(t) == local_date(now)]
    session: list[datetime] = []
    for t in times:  # atividade contínua mais recente (sem intervalo de 10 min)
        if session and t - session[-1] > SESSION_GAP:
            session = []
        session.append(t)
    if session and now - session[-1] > SESSION_GAP:
        session = []
    return gm.limits_status(s.daily_minutes_cap, s.break_reminder_minutes,
                            gm.active_minutes(times), gm.active_minutes(session))


def enforce_limits(db: Session, student_id: str) -> None:
    status = limits(db, student_id)
    if status.cap_reached:
        raise UsageLimitReached(status.daily_cap_min)
