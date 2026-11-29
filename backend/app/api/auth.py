from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.serializers import student_summary, user_dict
from app.auth import create_session, current_user, verify_password
from app.db import get_db
from app.models import SessionToken, StudentProfile, User
from app.models.accounts import Role
from app.seed import accounts as acc

router = APIRouter(prefix="/api/auth", tags=["autenticação"])


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)) -> dict:
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, detail={"code": "credenciais_invalidas", "message": "e-mail ou senha incorretos"})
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


@router.get("/contas-demo")
def demo_accounts() -> list[dict]:
    """Contas de exemplo para a tela de login (somente na PoC)."""
    out = [{"email": s.email, "name": s.name, "role": s.role, "note": s.note} for s in acc.STAFF]
    for fam in acc.FAMILIES:
        out.append({"email": fam.email, "name": fam.name, "role": "responsavel",
                    "note": "Responsável por " + ", ".join(c.name for c in fam.children)})
        out += [{"email": c.email, "name": c.name, "role": "aluno", "note": c.note} for c in fam.children]
    return [{**o, "password": acc.DEMO_PASSWORD} for o in out]
