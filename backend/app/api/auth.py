from typing import Literal

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.serializers import student_summary, user_dict
from app.auth import create_session, current_user, verify_password
from app.config import get_settings
from app.db import get_db
from app.models import SessionToken, StudentProfile, User
from app.models.accounts import ROLE_LABELS, Role
from app.seed import accounts as acc
from app.services import accounts
from app.services.accounts import invalid

router = APIRouter(prefix="/api/auth", tags=["autenticação"])


class LoginIn(BaseModel):
    email: str
    password: str
    # Cargo escolhido na tela de acesso. Opcional para clientes antigos.
    role: str | None = None


class SignupIn(BaseModel):
    role: Literal["responsavel", "aluno"] = "responsavel"
    name: str
    email: str
    password: str
    birth_date: str | None = None  # AAAA-MM-DD, obrigatória (validada em services/accounts)
    grade: int | None = None  # aluno
    guardian_email: str | None = None  # aluno: e-mail do responsável já cadastrado


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)) -> dict:
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise invalid(401, "credenciais_invalidas", "E-mail ou senha incorretos.")
    # Só depois da senha correta dizemos qual é o cargo da conta.
    if body.role and body.role != user.role:
        label = ROLE_LABELS.get(user.role, user.role)
        raise invalid(409, "cargo_diferente", f"Esta conta é de {label}. Escolha {label} para entrar.")
    return {"token": create_session(db, user), "user": user_dict(user)}


@router.post("/cadastro", status_code=201)
def signup(body: SignupIn, db: Session = Depends(get_db)) -> dict:
    """Cadastro aberto para responsável e aluno.

    O aluno informa o e-mail de um responsável já cadastrado: a conta nasce vinculada a ele,
    sem consentimento e sem turma. Professores são criados pela equipe da escola, e a equipe
    é provisionada pela plataforma, então o cadastro aberto não cria esses cargos.
    """
    if body.role == "aluno":
        if not body.guardian_email:
            raise invalid(422, "responsavel_invalido", "Informe o e-mail do seu responsável.")
        profile = accounts.create_student(db, name=body.name, email=body.email, password=body.password,
                                          grade=body.grade, guardian_email=body.guardian_email,
                                          birth_date=body.birth_date)
        user = profile.user
    else:
        user = accounts.create_user(db, name=body.name, email=body.email, password=body.password,
                                    role=Role.RESPONSAVEL, birth_date=body.birth_date)
    return {"token": create_session(db, user), "user": user_dict(user)}


@router.post("/logout")
def logout(authorization: str = Header(), db: Session = Depends(get_db)) -> dict:
    token = db.get(SessionToken, authorization.split(" ", 1)[-1].strip())
    if token:
        db.delete(token)
        db.commit()
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    out = {"user": user_dict(user)}
    if user.role == Role.ALUNO:
        out["student"] = student_summary(db, db.get(StudentProfile, user.id))
    if user.role == Role.RESPONSAVEL:
        children = db.scalars(select(StudentProfile).where(StudentProfile.guardian_id == user.id)).all()
        out["children"] = [student_summary(db, c) for c in children]
    return out


def _tag(label: str, tone: str = "neutral") -> dict:
    """Contexto curto do seletor de contas. tone: neutral | primary | accent (atenção)."""
    return {"label": label, "tone": tone}


def _class_names() -> dict[str, str]:
    return {class_id: name for class_id, name, _, _ in acc.CLASSES}


def _student_tags(child: acc.FamilyStudentDef) -> list[dict]:
    tags = [_tag(f"{child.grade}º ano")]
    if child.class_id:
        tags.append(_tag(f"Turma {_class_names()[child.class_id]}"))
    if not child.consent:
        tags.append(_tag("Aguardando autorização", "accent"))
    elif not child.placement_done:
        tags.append(_tag("Conta nova", "accent"))
    if child.highlight:
        tags.append(_tag(child.highlight, "primary"))
    return tags


def _guardian_tags(fam: acc.GuardianDef) -> list[dict]:
    count = len(fam.children)
    tags = [_tag(f"{count} {'filho' if count == 1 else 'filhos'}")]
    if any(not c.consent for c in fam.children):
        tags.append(_tag("Autorização pendente", "accent"))
    return tags


STAFF_TAGS = {
    "professor": [_tag(f"{len(acc.CLASSES)} turmas"), _tag("Revisa conteúdos", "primary")],
    "admin_escola": [_tag("Gestão da escola", "primary")],
}


def _quick_accounts() -> list[dict]:
    out = [{"email": s.email, "name": s.name, "role": s.role, "note": s.note, "tags": STAFF_TAGS.get(s.role, [])}
           for s in acc.STAFF]
    for fam in acc.FAMILIES:
        out.append({"email": fam.email, "name": fam.name, "role": "responsavel",
                    "note": "Responsável por " + " e ".join(c.name.split()[0] for c in fam.children),
                    "tags": _guardian_tags(fam)})
        out += [{"email": c.email, "name": c.name, "role": "aluno", "note": c.note, "tags": _student_tags(c)}
                for c in fam.children]
    return [{**o, "role_label": ROLE_LABELS[o["role"]]} for o in out]


class QuickLoginIn(BaseModel):
    email: str


@router.get("/contas-demo")
def demo_accounts() -> list[dict]:
    """Contas de teste do seed para o acesso rápido da tela de login. Nunca inclui senha.

    Vazia quando QUICK_LOGIN_ENABLED=false (produção).
    """
    return _quick_accounts() if get_settings().quick_login_enabled else []


@router.post("/acesso-rapido")
def quick_login(body: QuickLoginIn, db: Session = Depends(get_db)) -> dict:
    """Abre sessão numa conta de teste do seed sem senha no navegador.

    Só vale para os e-mails da lista de contas de teste e só com QUICK_LOGIN_ENABLED ligado;
    qualquer outro e-mail recebe 404, como se a rota não existisse.
    """
    email = body.email.strip().lower()
    allowed = {a["email"] for a in _quick_accounts()}
    if not get_settings().quick_login_enabled or email not in allowed:
        raise invalid(404, "nao_encontrado", "Conta não disponível para acesso rápido.")
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        raise invalid(404, "nao_encontrado", "Conta não disponível para acesso rápido.")
    return {"token": create_session(db, user), "user": user_dict(user)}
