"""Painel do professor: progresso, lacunas e ritmo da turma (somente alunos com consentimento).

Além do mapa de domínio e das lacunas, o painel traz leituras para turmas grandes (até 150):
gargalos de pré-requisito, alunos em risco sem reforço, persistência num mesmo conteúdo,
regularidade semanal, adesão às tarefas, dispersão por capítulo, concentração de lacunas por
habilidade BNCC e status de nivelamento/autorização/WhatsApp. Tudo calculado por código.
"""

from collections import defaultdict
from datetime import timedelta
from statistics import mean

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import diagnostico
from app.domain.node_state import NodeState, is_completed
from app.errors import NotFound
from app.models import AnswerEvent, DiagnosisSession, Homework, SchoolClass, StudentProfile, User, WhatsAppContact
from app.models.base import utcnow
from app.services import access, graph_service, homework_service, learning, whatsapp_pairing

GAP_WINDOW = timedelta(days=30)
TOP_GAPS = 8
TOP_SKILLS = 12
TOP_BOTTLENECKS = 6
LOW = 0.5  # abaixo disso o domínio é baixo
INTERMEDIATE = 0.65  # entre LOW e isto, intermediário: vale atenção preventiva
STUCK_ATTEMPTS = 6  # tentativas num mesmo nó, nos últimos 30 dias, sem concluir
WEEK = timedelta(days=7)
REGULARITY_BUCKETS = (("0", 0, 0), ("1-2", 1, 2), ("3-4", 3, 4), ("5+", 5, 7))


def _people(ids, names: dict[str, str], avatars: dict[str, str]) -> list[dict]:
    return sorted(({"id": s, "name": names[s], "avatar": avatars[s]} for s in ids if s in names),
                  key=lambda p: p["name"])


def class_dashboard(db: Session, teacher: User, class_id: str) -> dict:
    cls = db.get(SchoolClass, class_id)
    if cls is None or cls.teacher_id != teacher.id:
        raise NotFound("turma não encontrada")
    lg = graph_service.load(db)
    now = utcnow()
    members = [m.student_id for m in cls.members if access.has_consent(db, m.student_id)]
    pending_consent = [m.student_id for m in cls.members if m.student_id not in members]
    chapters = [c for d in ("matematica", "lingua_portuguesa") for c in lg.graph.chapters_in(d)]
    homeworks = db.scalars(select(Homework).where(Homework.class_id == cls.id).order_by(Homework.created_at.desc())).all()
    hw_summaries = [homework_service.teacher_summary(db, hw) for hw in homeworks]
    hw_done_by_student = _homework_done_by_student(db, homeworks)

    students = []
    gap_students: dict[str, set[str]] = defaultdict(set)
    remediation: dict[str, set[str]] = defaultdict(set)
    low_by_node: dict[str, set[str]] = defaultdict(set)
    chapter_values: dict[str, list[float]] = defaultdict(list)
    bottleneck_students: dict[str, set[str]] = defaultdict(set)
    bottleneck_targets: dict[str, set[str]] = defaultdict(set)

    for sid in members:
        user = db.get(User, sid)
        profile = db.get(StudentProfile, sid)
        by_chapter = learning.chapter_masteries(db, sid)
        for ch, v in by_chapter.items():
            chapter_values[ch].append(v)
        placed = profile.placement_status == "concluido"
        evs = learning.evaluations(db, sid) if placed else {}
        mastery = learning.masteries(db, sid) if placed else {}
        in_remediation = [n for n, ev in evs.items() if ev.state == NodeState.EM_REMEDIACAO]
        for n in in_remediation:
            remediation[n].add(sid)

        sessions = db.scalars(select(DiagnosisSession).where(
            DiagnosisSession.student_id == sid, DiagnosisSession.created_at >= now - GAP_WINDOW,
        )).all()
        for s in sessions:
            for g in s.gaps:
                gap_students[g].add(sid)
                bottleneck_students[g].add(sid)
                bottleneck_targets[g].add(s.target_node_id)

        # Domínio baixo/intermediário em habilidade liberada, ainda fora do reforço.
        risk_nodes = [
            n for n, ev in evs.items()
            if ev.unlocked and ev.state in (NodeState.EM_ANDAMENTO, NodeState.CONCLUIDO_ENFRAQUECENDO)
            and mastery.get(n, 1) < INTERMEDIATE
        ]
        for n, ev in evs.items():
            if ev.unlocked and not is_completed(ev.state) and mastery.get(n, 1) < LOW:
                low_by_node[n].add(sid)

        events = db.execute(select(AnswerEvent.nodes, AnswerEvent.answered_at).where(
            AnswerEvent.student_id == sid, AnswerEvent.answered_at >= now - GAP_WINDOW,
        )).all()
        attempts: dict[str, int] = defaultdict(int)
        for nodes, _ in events:
            for node, _w in nodes:
                attempts[node] += 1
        stuck = sorted(
            ({"node_id": n, "title": lg.nodes[n].title, "attempts": k, "mastery": round(mastery.get(n, 0), 4)}
             for n, k in attempts.items()
             if k >= STUCK_ATTEMPTS and n in evs and not is_completed(evs[n].state)),
            key=lambda x: -x["attempts"],
        )[:3]
        active_days_week = len({at.date() for _, at in events if at >= now - WEEK})
        last = db.scalar(select(AnswerEvent.answered_at).where(AnswerEvent.student_id == sid)
                         .order_by(AnswerEvent.answered_at.desc()).limit(1))
        open_review = diagnostico.active(db, sid)
        contact = db.get(WhatsAppContact, sid)
        assigned = sum(1 for hw in homeworks if any(t.student_id == sid for t in hw.targets))
        students.append({
            "id": sid, "name": user.name, "xp": profile.xp, "avatar": profile.avatar,
            "placement_status": profile.placement_status,
            "chapters": {ch: round(v, 4) for ch, v in by_chapter.items()},
            "mastery_avg": round(mean(by_chapter.values()), 4) if by_chapter else 0.0,
            "completed_nodes": sum(1 for ev in evs.values() if is_completed(ev.state)),
            "remediation_nodes": len(in_remediation),
            "days_since_last_activity": (now.date() - last.date()).days if last else None,
            "open_review": open_review.target_node_id if open_review else None,
            "risk_nodes": len(risk_nodes),
            "at_risk": placed and bool(risk_nodes) and not in_remediation and not open_review,
            "stuck": stuck,
            "active_days_week": active_days_week,
            "homework": {"assigned": assigned, "completed": hw_done_by_student.get(sid, 0)},
            "whatsapp": contact.status if contact else None,
        })

    names = {s["id"]: s["name"] for s in students}
    avatars = {s["id"]: s["avatar"] for s in students}
    affected = {n: gap_students[n] | remediation[n] for n in set(gap_students) | set(remediation)}
    gaps = sorted(affected.items(), key=lambda kv: (-len(kv[1]), lg.graph.topo_index(kv[0])))[:TOP_GAPS]
    n = len(members) or 1

    def node_ref(node: str) -> dict:
        return {"id": node, "title": lg.nodes[node].title, "chapter": lg.graph.chapter_of(node).title}

    bottlenecks = sorted(bottleneck_students.items(), key=lambda kv: (-len(kv[1]), lg.graph.topo_index(kv[0])))
    skill_rows = sorted(low_by_node.items(), key=lambda kv: (-len(kv[1]), lg.graph.topo_index(kv[0])))[:TOP_SKILLS]
    assigned_total = sum(h["targets"] for h in hw_summaries)
    completed_total = sum(h["completed"] for h in hw_summaries)
    today = now.date()

    return {
        "class": {"id": cls.id, "name": cls.name, "grade": cls.grade, "size": len(cls.members),
                  "consented": len(members), "max_size": cls.max_size},
        "chapters": [
            {"id": c.id, "title": c.title, "discipline": c.discipline,
             "class_mastery": round(sum(chapter_values[c.id]) / n, 4),
             "min": round(min(chapter_values[c.id]), 4) if chapter_values[c.id] else 0.0,
             "max": round(max(chapter_values[c.id]), 4) if chapter_values[c.id] else 0.0,
             "below_low": sum(1 for v in chapter_values[c.id] if v < LOW)}
            for c in chapters
        ],
        "students": sorted(students, key=lambda s: s["name"]),
        "gaps": [
            {"node_id": node, "title": lg.nodes[node].title, "chapter": lg.graph.chapter_of(node).title,
             "students": sorted(names[s] for s in sids if s in names), "count": len(sids),
             "people": _people(sids, names, avatars),
             "from_diagnosis": len(gap_students[node]), "in_remediation": len(remediation[node])}
            for node, sids in gaps
        ],
        # Uma mesma base anterior que derruba tópicos mais avançados para vários alunos.
        "bottlenecks": [
            {"base": node_ref(base), "count": len(sids), "people": _people(sids, names, avatars),
             "targets": [node_ref(t) for t in sorted(bottleneck_targets[base], key=lg.graph.topo_index)],
             "cross_chapter": any(lg.graph.chapter_of(t).id != lg.graph.chapter_of(base).id
                                  for t in bottleneck_targets[base])}
            for base, sids in bottlenecks[:TOP_BOTTLENECKS]
        ],
        # Concentração de domínio baixo por habilidade BNCC (habilidades já liberadas).
        "skills": [
            {**node_ref(node), "count": len(sids), "share": round(len(sids) / n, 4),
             "people": _people(sids, names, avatars)}
            for node, sids in skill_rows
        ],
        "regularity": [
            {"label": label, "students": sum(1 for s in students if lo <= s["active_days_week"] <= hi)}
            for label, lo, hi in REGULARITY_BUCKETS
        ],
        "homework_adherence": {
            "assigned": assigned_total, "completed": completed_total,
            "rate": round(completed_total / assigned_total, 4) if assigned_total else None,
            "overdue": sum(1 for hw, h in zip(homeworks, hw_summaries)
                           if hw.due_date and hw.due_date < today and h["completed"] < h["targets"]),
        },
        "status": {
            "placement_done": sum(1 for s in students if s["placement_status"] == "concluido"),
            "placement_pending": sum(1 for s in students if s["placement_status"] != "concluido"),
            "consent_pending": len(pending_consent),
            "consent_pending_names": sorted(db.get(User, sid).name for sid in pending_consent),
            "whatsapp_linked": sum(1 for s in students if s["whatsapp"] == whatsapp_pairing.LINKED),
        },
        "thresholds": {"low": LOW, "intermediate": INTERMEDIATE, "stuck_attempts": STUCK_ATTEMPTS},
        "homeworks": hw_summaries,
    }


def _homework_done_by_student(db: Session, homeworks: list[Homework]) -> dict[str, int]:
    """Quantas tarefas da turma cada aluno concluiu (todas as questões respondidas)."""
    from app.models import HomeworkAnswer

    done: dict[str, int] = defaultdict(int)
    for hw in homeworks:
        n_items = len(hw.items)
        per_student: dict[str, int] = defaultdict(int)
        for sid in db.scalars(select(HomeworkAnswer.student_id).where(HomeworkAnswer.homework_id == hw.id)).all():
            per_student[sid] += 1
        for sid, k in per_student.items():
            if n_items and k >= n_items:
                done[sid] += 1
    return done
