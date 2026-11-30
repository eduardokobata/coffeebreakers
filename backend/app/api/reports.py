"""Relatórios: cada público vê a sua visão dos mesmos dados (aluno, responsável, professor)."""

import re
import unicodedata

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.agents import redator
from app.auth import current_user, require_role
from app.db import get_db
from app.domain.report_templates import Audience
from app.models import AuditLog, StudentProfile, User
from app.models.accounts import Role
from app.models.base import utcnow
from app.services import access, class_report, report_pdf
from app.services.gamification_service import local_date

router = APIRouter(tags=["relatórios"])

AUDIENCE_BY_ROLE = {Role.ALUNO: Audience.ALUNO, Role.RESPONSAVEL: Audience.RESPONSAVEL, Role.PROFESSOR: Audience.PROFESSOR}


def _audience(db: Session, user: User, student_id: str) -> Audience:
    if user.role not in AUDIENCE_BY_ROLE:
        raise HTTPException(403, detail={"code": "papel_nao_permitido", "message": "relatórios são do aluno, da família e do professor"})
    access.ensure_can_view(db, user, student_id)
    access.require_consent(db, student_id)
    return AUDIENCE_BY_ROLE[user.role]


@router.get("/api/relatorios/{student_id}")
def get_report(student_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Relatório do dia (do lote diário ou gerado agora) na visão do público de quem pede."""
    return redator.report_dict(redator.get_or_write(db, student_id, _audience(db, user, student_id)))


@router.post("/api/relatorios/{student_id}/gerar")
def regenerate(student_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    return redator.report_dict(redator.write_report(db, student_id, _audience(db, user, student_id)))


def _ascii_name(name: str) -> str:
    """Cabeçalhos HTTP são ASCII: 'turma-7º B' vira 'turma-7B'."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9._-]+", "", plain.replace(" ", "-")) or "relatorio.pdf"


def _pdf(content: bytes, filename: str) -> Response:
    return Response(content, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{_ascii_name(filename)}"'})


@router.get("/api/relatorios/{student_id}/pdf")
def report_pdf_export(student_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> Response:
    """Exporta o relatório em PDF. Leva dados da criança para fora do app: fica registrado na auditoria."""
    audience = _audience(db, user, student_id)
    report = redator.get_or_write(db, student_id, audience)
    profile = db.get(StudentProfile, student_id)
    content = report_pdf.student_report(redator.report_dict(report), profile.user.name, profile.grade)
    db.add(AuditLog(actor_id=user.id, action="exportou_pdf_relatorio", subject_id=student_id,
                    meta={"publico": audience.value, "relatorio": report.id}))
    db.commit()
    return _pdf(content, f"relatorio-{audience.value}-{report.day.isoformat()}.pdf")


@router.get("/api/professor/turmas/{class_id}/relatorio.pdf")
def class_pdf_export(class_id: str, user: User = Depends(require_role(Role.PROFESSOR)), db: Session = Depends(get_db)) -> Response:
    dashboard = class_report.class_dashboard(db, user, class_id)
    content = report_pdf.class_report(dashboard, user.name, local_date(utcnow()).isoformat())
    db.add(AuditLog(actor_id=user.id, action="exportou_pdf_turma", subject_id=class_id, meta={}))
    db.commit()
    return _pdf(content, f"turma-{dashboard['class']['name']}.pdf")


@router.post("/api/relatorios/lote")
def run_batch(user: User = Depends(require_role(Role.PROFESSOR, Role.ADMIN_ESCOLA)), db: Session = Depends(get_db)) -> dict:
    """Roda o lote diário agora (o normal é o agendamento: python -m app.jobs.daily_reports)."""
    return redator.run_daily(db)
