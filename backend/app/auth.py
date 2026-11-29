"""Autenticação de demonstração: senha com PBKDF2 e token opaco em tabela de sessão."""

import hashlib
import hmac
import secrets
from collections.abc import Callable

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import SessionToken, User

_ITERATIONS = 120_000


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITERATIONS).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    salt, _ = stored.split("$", 1)
    return hmac.compare_digest(hash_password(password, salt), stored)


def create_session(db: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    db.add(SessionToken(token=token, user_id=user.id))
    db.commit()
    return token


def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, detail={"code": "nao_autenticado", "message": "faça login"})
    session = db.get(SessionToken, authorization.split(" ", 1)[1].strip())
    if session is None:
        raise HTTPException(401, detail={"code": "sessao_invalida", "message": "sessão expirada; faça login"})
    user = db.get(User, session.user_id)
    if user is None:
        raise HTTPException(401, detail={"code": "sessao_invalida", "message": "usuário não existe"})
    return user


def require_role(*roles: str) -> Callable[..., User]:
    def dependency(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, detail={"code": "papel_nao_permitido", "message": "acesso não permitido para este papel"})
        return user

    return dependency
