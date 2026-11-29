"""Agente redator de relatórios (lote diário e sob demanda).

1. O código calcula os fatos a partir dos dados do aluno (domain/report_facts).
2. O LLM redige o texto para cada público (aluno, responsável, professor).
3. O validador factual recusa números/habilidades inventados e linguagem alarmante;
   nesse caso fica o texto padrão gerado por código, e o motivo é registrado.
"""

import dataclasses
from collections import defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.gamification import player_level
from app.domain.report_facts import ReportFacts, build_facts
from app.domain.report_templates import Audience, has_enough_data, render, render_insufficient
from app.domain.report_validator import validate
from app.llm import LLMUnavailable, get_provider
from app.models import AnswerEvent, DiagnosisSession, MasterySnapshot, Report, StudentProfile, User
from app.models.base import utcnow
from app.services import access, graph_service, learning
from app.services.gamification_service import local_date

GAP_WINDOW = timedelta(days=30)
AUDIENCES = (Audience.ALUNO, Audience.RESPONSAVEL, Audience.PROFESSOR)
GENERATOR_LABEL = {
    "template": "Texto padrão montado a partir dos dados",
    "template:fallback": "Texto padrão (o texto do assistente não passou na conferência automática)",
}


def build_student_facts(db: Session, student_id: str, now: datetime | None = None) -> tuple[ReportFacts, int]:
    """Fatos do relatório e o total de respostas (para a regra de dados mínimos)."""
    now = now or utcnow()
    lg = graph_service.load(db)
    profile = db.get(StudentProfile, student_id)
    user = db.get(User, student_id)
    masteries = learning.masteries(db, student_id)
    evaluations = learning.evaluations(db, student_id)
    events = db.scalars(select(AnswerEvent).where(
        AnswerEvent.student_id == student_id, AnswerEvent.context != "nivelamento", AnswerEvent.answered_at <= now,
    )).all()
    answers = [(e.answered_at, [n for n, _ in e.nodes], e.correct) for e in events]
    gaps: list[tuple[str, str]] = []
    for s in db.scalars(select(DiagnosisSession).where(
        DiagnosisSession.student_id == student_id, DiagnosisSession.created_at >= now - GAP_WINDOW,
    ).order_by(DiagnosisSession.created_at.desc())).all():
        # lacuna "aberta": o domínio ainda não chegou aos 80%
        gaps += [(g, s.target_node_id) for g in s.gaps if g in lg.nodes and masteries[g] < 0.8]
    history: dict[str, list[tuple[date, float]]] = defaultdict(list)
    for snap in db.scalars(select(MasterySnapshot).where(MasterySnapshot.student_id == student_id)).all():
        history[snap.chapter_id].append((snap.day, snap.mastery))
    facts = build_facts(
        student_name=user.name, graph=lg.graph, masteries=masteries, evaluations=evaluations, answers=answers,
        gaps=gaps, chapter_history=history, as_of=now, xp=profile.xp, level=player_level(profile.xp).level,
    )
    return facts, len(answers)


def facts_dict(facts: ReportFacts) -> dict:
    data = dataclasses.asdict(facts)
    data["as_of"] = facts.as_of.isoformat()
    for t, src in zip(data["trends"], facts.trends):
        t["direction"] = src.direction
    return data


def write_report(db: Session, student_id: str, audience: Audience, now: datetime | None = None) -> Report:
    access.require_consent(db, student_id)
    now = now or utcnow()
    facts, total = build_student_facts(db, student_id, now)
    problems: list[str] = []
    if not has_enough_data(total):
        text, generator = render_insufficient(audience, facts), "template"
    else:
        reference = render(audience, facts)
        provider = get_provider()
        try:
            text, generator = provider.write_report(facts_dict(facts), audience.value, reference), f"llm:{provider.name}"
        except LLMUnavailable as exc:
            text, generator, problems = reference, "template", [f"LLM indisponível: {exc}"]
        check = validate(text, facts)
        if not check.ok:
            text, generator, problems = reference, "template:fallback", check.problems
    day = local_date(now)
    report = db.scalar(select(Report).where(Report.student_id == student_id, Report.audience == audience.value,
                                            Report.day == day))
    if report is None:
        report = Report(student_id=student_id, audience=audience.value, day=day)
        db.add(report)
    report.facts, report.text, report.generator, report.problems = facts_dict(facts), text, generator, problems
    report.created_at = now
    db.commit()
    return report


def latest(db: Session, student_id: str, audience: Audience) -> Report | None:
    return db.scalar(select(Report).where(Report.student_id == student_id, Report.audience == audience.value)
                     .order_by(Report.day.desc(), Report.created_at.desc()))


def get_or_write(db: Session, student_id: str, audience: Audience) -> Report:
    """O do dia, se já existir (lote diário); senão gera agora."""
    access.require_consent(db, student_id)
    report = latest(db, student_id, audience)
    if report is None or report.day != local_date(utcnow()):
        report = write_report(db, student_id, audience)
    return report


def report_dict(report: Report) -> dict:
    is_llm = report.generator.startswith("llm:")
    return {
        "id": report.id, "student_id": report.student_id, "audience": report.audience, "day": report.day.isoformat(),
        "text": report.text, "generator": report.generator, "problems": report.problems,
        "generator_label": "Texto redigido por IA a partir dos dados e conferido automaticamente" if is_llm
        else GENERATOR_LABEL.get(report.generator, report.generator),
        "facts": report.facts, "created_at": report.created_at.isoformat(),
    }


def run_daily(db: Session, now: datetime | None = None) -> dict:
    """Lote diário: um relatório por aluno (com consentimento e nivelamento feito) e por público."""
    now = now or utcnow()
    done = skipped = fallbacks = 0
    for profile in db.scalars(select(StudentProfile)).all():
        if not access.has_consent(db, profile.user_id) or profile.placement_status != "concluido":
            skipped += 1
            continue
        for audience in AUDIENCES:
            report = write_report(db, profile.user_id, audience, now)
            fallbacks += report.generator == "template:fallback"
            done += 1
    return {"reports": done, "students_skipped": skipped, "factual_fallbacks": fallbacks, "day": local_date(now).isoformat()}
