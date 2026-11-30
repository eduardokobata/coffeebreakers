"""Painel do professor: progresso e lacunas da turma (somente alunos com consentimento)."""

from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import diagnostico
from app.domain.node_state import NodeState, is_completed
from app.errors import NotFound
from app.models import AnswerEvent, DiagnosisSession, Homework, SchoolClass, StudentProfile, User
from app.models.base import utcnow
from app.services import access, graph_service, homework_service, learning

GAP_WINDOW = timedelta(days=30)
TOP_GAPS = 8


def class_dashboard(db: Session, teacher: User, class_id: str) -> dict:
    cls = db.get(SchoolClass, class_id)
    if cls is None or cls.teacher_id != teacher.id:
        raise NotFound("turma não encontrada")
    lg = graph_service.load(db)
    now = utcnow()
    members = [m.student_id for m in cls.members if access.has_consent(db, m.student_id)]
    chapters = [c for d in ("matematica", "lingua_portuguesa") for c in lg.graph.chapters_in(d)]

    students = []
    gap_students: dict[str, set[str]] = defaultdict(set)
    remediation: dict[str, set[str]] = defaultdict(set)
    sums: dict[str, float] = defaultdict(float)
    for sid in members:
        user = db.get(User, sid)
        profile = db.get(StudentProfile, sid)
        by_chapter = learning.chapter_masteries(db, sid)
        for ch, v in by_chapter.items():
            sums[ch] += v
        evs = learning.evaluations(db, sid) if profile.placement_status == "concluido" else {}
        for n, ev in evs.items():
            if ev.state == NodeState.EM_REMEDIACAO:
                remediation[n].add(sid)
        for s in db.scalars(select(DiagnosisSession).where(
            DiagnosisSession.student_id == sid, DiagnosisSession.created_at >= now - GAP_WINDOW,
        )).all():
            for g in s.gaps:
                gap_students[g].add(sid)
        last = db.scalar(select(AnswerEvent.answered_at).where(AnswerEvent.student_id == sid)
                         .order_by(AnswerEvent.answered_at.desc()).limit(1))
        open_review = diagnostico.active(db, sid)
        students.append({
            "id": sid, "name": user.name, "xp": profile.xp, "avatar": profile.avatar,
            "placement_status": profile.placement_status,
            "chapters": {ch: round(v, 4) for ch, v in by_chapter.items()},
            "completed_nodes": sum(1 for ev in evs.values() if is_completed(ev.state)),
            "remediation_nodes": sum(1 for ev in evs.values() if ev.state == NodeState.EM_REMEDIACAO),
            "days_since_last_activity": (now.date() - last.date()).days if last else None,
            "open_review": open_review.target_node_id if open_review else None,
        })

    names = {s["id"]: s["name"] for s in students}
    avatars = {s["id"]: s["avatar"] for s in students}
    affected = {n: gap_students[n] | remediation[n] for n in set(gap_students) | set(remediation)}
    gaps = sorted(affected.items(), key=lambda kv: (-len(kv[1]), lg.graph.topo_index(kv[0])))[:TOP_GAPS]
    homeworks = db.scalars(select(Homework).where(Homework.class_id == cls.id).order_by(Homework.created_at.desc())).all()
    n = len(members) or 1
    return {
        "class": {"id": cls.id, "name": cls.name, "grade": cls.grade, "size": len(cls.members),
                  "consented": len(members), "max_size": cls.max_size},
        "chapters": [{"id": c.id, "title": c.title, "discipline": c.discipline,
                      "class_mastery": round(sums[c.id] / n, 4)} for c in chapters],
        "students": sorted(students, key=lambda s: s["name"]),
        "gaps": [
            {"node_id": node, "title": lg.nodes[node].title, "chapter": lg.graph.chapter_of(node).title,
             "students": sorted(names[s] for s in sids if s in names), "count": len(sids),
             "people": sorted(({"id": s, "name": names[s], "avatar": avatars[s]} for s in sids if s in names),
                              key=lambda p: p["name"]),
             "from_diagnosis": len(gap_students[node]), "in_remediation": len(remediation[node])}
            for node, sids in gaps
        ],
        "homeworks": [homework_service.teacher_summary(db, hw) for hw in homeworks],
    }
