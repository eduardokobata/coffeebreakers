"""Métricas do piloto (seção 11): retenção semanal e popularidade da gamificação.

Popularidade não é valor de aprendizagem e uso não é conhecimento: a tela só
mostra os números, sem juízo.
"""

from collections import defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import require_role
from app.db import get_db
from app.models import (AnswerEvent, ClassMembership, EngagementEvent, MinigameSession, MinigameVariant, SchoolClass,
                        StudentBadge, StudentProfile, User)
from app.models.accounts import Role
from app.models.base import utcnow
from app.services import access
from app.services.gamification_service import local_date

router = APIRouter(prefix="/api/metricas", tags=["métricas do piloto"])


def _students_in_scope(db: Session, user: User) -> set[str]:
    q = select(StudentProfile.user_id)
    if user.role == Role.ADMIN_ESCOLA:  # a escola inteira
        q = q.join(User, User.id == StudentProfile.user_id).where(User.school_id == user.school_id)
    else:  # professor: alunos das turmas dele
        q = (q.join(ClassMembership, ClassMembership.student_id == StudentProfile.user_id)
             .join(SchoolClass, SchoolClass.id == ClassMembership.class_id)
             .where(SchoolClass.teacher_id == user.id))
    return {sid for sid in db.scalars(q).all() if access.has_consent(db, sid)}


@router.get("/engajamento")
def engagement(dias: int = 28, user: User = Depends(require_role(Role.PROFESSOR, Role.ADMIN_ESCOLA)),
               db: Session = Depends(get_db)) -> dict:
    now = utcnow()
    since = now - timedelta(days=dias)
    students = _students_in_scope(db, user)

    events = [e for e in db.scalars(select(EngagementEvent).where(EngagementEvent.at >= since)).all()
              if e.student_id in students]
    by_feature: dict[str, dict] = defaultdict(lambda: {"events": 0, "students": set()})
    for e in events:
        by_feature[e.feature]["events"] += 1
        by_feature[e.feature]["students"].add(e.student_id)
    features = sorted(
        ({"feature": f, "events": v["events"], "students": len(v["students"])} for f, v in by_feature.items()),
        key=lambda x: -x["students"],
    )

    weeks = []
    for w in range(4, 0, -1):
        start, end = now - timedelta(days=7 * w), now - timedelta(days=7 * (w - 1))
        active = {sid for sid, at in db.execute(
            select(AnswerEvent.student_id, AnswerEvent.answered_at)
            .where(AnswerEvent.answered_at >= start, AnswerEvent.answered_at < end)
        ).all() if sid in students}
        weeks.append({"week_start": local_date(start).isoformat(), "active": len(active), "total": len(students),
                      "rate": round(len(active) / len(students), 3) if students else 0.0})

    games: dict[str, dict] = defaultdict(lambda: {"plays": 0, "score_sum": 0.0})
    for template_id, score, sid in db.execute(
        select(MinigameVariant.template_id, MinigameSession.score, MinigameSession.student_id)
        .join(MinigameVariant, MinigameVariant.id == MinigameSession.variant_id)
        .where(MinigameSession.started_at >= since, MinigameSession.score.is_not(None))
    ).all():
        if sid in students:
            games[template_id]["plays"] += 1
            games[template_id]["score_sum"] += score

    badges: dict[str, int] = defaultdict(int)
    for badge_id, sid in db.execute(select(StudentBadge.badge_id, StudentBadge.student_id)).all():
        if sid in students:
            badges[badge_id] += 1

    return {
        "days": dias,
        "students": len(students),
        "features": features,
        "weekly_active": weeks,
        "games": [{"template_id": t, "plays": v["plays"], "avg_score": round(v["score_sum"] / v["plays"], 3)}
                  for t, v in sorted(games.items(), key=lambda kv: -kv[1]["plays"])],
        "badges": dict(badges),
        "caveat": "Popularidade e uso não medem aprendizagem; a progressão precisa de verificação externa.",
    }
