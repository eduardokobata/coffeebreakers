from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.serializers import student_summary
from app.auth import hash_password, require_role
from app.db import get_db
from app.domain.consent import require_guardian_of
from app.models import ClassMembership, ConsentRecord, StudentProfile, User
from app.models.accounts import Role
from app.models.base import utcnow
from app.services import access
from app.services import whatsapp_pairing
from app.config import get_settings

router = APIRouter(prefix="/api/responsavel", tags=["responsável"])
guardian_only = require_role(Role.RESPONSAVEL)


class ChildIn(BaseModel):
    name: str = Field(min_length=2)
    email: str
    password: str = Field(min_length=6)
    grade: int = Field(ge=6, le=9)


class WhatsAppPhoneIn(BaseModel):
    phone: str = Field(min_length=8, max_length=40)


def _child(db: Session, guardian: User, student_id: str) -> StudentProfile:
    profile = access.get_profile(db, student_id)
    require_guardian_of(guardian.id, profile.guardian_id)
    return profile


@router.get("/filhos")
def children(user: User = Depends(guardian_only), db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(StudentProfile).where(StudentProfile.guardian_id == user.id)).all()
    return [student_summary(db, p) for p in rows]


@router.post("/filhos", status_code=201)
def create_child(body: ChildIn, user: User = Depends(guardian_only), db: Session = Depends(get_db)) -> dict:
    """A conta da criança nasce pendurada no responsável (hierarquia de contas), ainda sem consentimento."""
    email = body.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, detail={"code": "email_em_uso", "message": "e-mail já cadastrado"})
    child = User(email=email, name=body.name, role=Role.ALUNO, password_hash=hash_password(body.password))
    db.add(child)
    db.flush()
    profile = StudentProfile(user_id=child.id, guardian_id=user.id, grade=body.grade)
    db.add(profile)
    db.commit()
    return student_summary(db, profile)


@router.post("/filhos/{student_id}/consentimento")
def grant_consent(student_id: str, user: User = Depends(guardian_only), db: Session = Depends(get_db)) -> dict:
    profile = _child(db, user, student_id)
    if not access.has_consent(db, student_id):
        db.add(ConsentRecord(guardian_id=user.id, student_id=student_id, granted_at=utcnow()))
        db.commit()
    return student_summary(db, profile)


@router.delete("/filhos/{student_id}/consentimento")
def revoke_consent(student_id: str, user: User = Depends(guardian_only), db: Session = Depends(get_db)) -> dict:
    """Revoga o consentimento: o app para de tratar os dados e a criança sai das turmas."""
    profile = _child(db, user, student_id)
    now = utcnow()
    for record in db.scalars(
        select(ConsentRecord).where(ConsentRecord.student_id == student_id, ConsentRecord.revoked_at.is_(None))
    ).all():
        record.revoked_at = now
    whatsapp_pairing.disable_for_consent(db, student_id, now)
    removed = db.execute(delete(ClassMembership).where(ClassMembership.student_id == student_id)).rowcount
    db.commit()
    return {**student_summary(db, profile), "removed_from_classes": removed}


@router.get("/filhos/{student_id}/whatsapp")
def whatsapp_contact(student_id: str, user: User = Depends(guardian_only), db: Session = Depends(get_db)) -> dict:
    _child(db, user, student_id)
    return whatsapp_pairing.contact_view(whatsapp_pairing.contact_for_student(db, student_id))


@router.put("/filhos/{student_id}/whatsapp")
def set_whatsapp_contact(student_id: str, body: WhatsAppPhoneIn, user: User = Depends(guardian_only),
                         db: Session = Depends(get_db)) -> dict:
    _child(db, user, student_id)
    try:
        contact = whatsapp_pairing.register_phone(db, student_id, body.phone)
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "telefone_invalido", "message": str(exc)}) from exc
    db.commit()
    return whatsapp_pairing.contact_view(contact)


@router.post("/filhos/{student_id}/whatsapp/pareamento")
def create_whatsapp_pairing_code(student_id: str, user: User = Depends(guardian_only),
                                  db: Session = Depends(get_db)) -> dict:
    _child(db, user, student_id)
    try:
        code, token = whatsapp_pairing.issue_pairing_code(
            db, student_id, get_settings().whatsapp_pairing_ttl_minutes
        )
    except ValueError as exc:
        raise HTTPException(422, detail={"code": "pareamento_indisponivel", "message": str(exc)}) from exc
    db.commit()
    return {
        "code": code,
        "expires_at": token.expires_at.isoformat(),
        "instruction": f"No WhatsApp cadastrado, envie: VINCULAR {code}",
    }


@router.delete("/filhos/{student_id}/whatsapp")
def unlink_whatsapp_contact(student_id: str, user: User = Depends(guardian_only), db: Session = Depends(get_db)) -> dict:
    _child(db, user, student_id)
    whatsapp_pairing.unlink_phone(db, student_id)
    db.commit()
    return whatsapp_pairing.contact_view(None)


CONSENT_TERMS = {
    "version": "poc-1",
    "title": "Autorização de uso dos dados da criança (versão de demonstração)",
    "items": [
        "O app registra as respostas da criança para estimar o que ela já domina e sugerir o próximo passo.",
        "Professores das turmas em que a criança estiver veem o progresso dela; a escola só vê as listas de turma.",
        "Você pode retirar a autorização a qualquer momento: o app para de usar os dados e a criança sai das turmas.",
        "Para estudar pelo WhatsApp, você informa o número da criança e ela própria inicia a vinculação com um código temporário.",
        "Nesta PoC todos os dados são sintéticos. Os termos definitivos dependem da revisão jurídica (LGPD art. 14 e ECA Digital).",
    ],
}


@router.get("/termos")
def consent_terms(user: User = Depends(guardian_only)) -> dict:
    return CONSENT_TERMS
