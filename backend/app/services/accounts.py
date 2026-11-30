"""Criação de contas com as regras de vínculo do Marco.

- Responsável: cadastro público.
- Aluno: criado pelo professor ou pelo próprio aluno, sempre vinculado a um responsável
  existente; nasce sem consentimento e sem turma (quem aloca em turma é a escola).
- Professor: criado pela equipe da escola.
- Equipe: provisionada pela plataforma (seed), sem cadastro aberto.

Toda conta informa a data de nascimento; responsável, professor e equipe precisam ter
18 anos ou mais (app/domain/age.py). A data não é editada depois do cadastro.
"""

import re
from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.domain.age import BirthDateError, check_birth_date, parse_birth_date
from app.models import StudentProfile, User
from app.models.accounts import Role
from app.models.base import utcnow
from app.services.gamification_service import local_date

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
PASSWORD_MIN, PASSWORD_MAX = 8, 128
GRADE_MIN, GRADE_MAX = 1, 9  # Ensino Fundamental I e II


def invalid(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


def clean_name(value: str) -> str:
    name = " ".join(value.split())
    if len(name) < 3 or len(name) > 200:
        raise invalid(422, "nome_invalido", "Informe o nome completo.")
    return name


def clean_email(value: str, field: str = "email") -> str:
    email = value.strip().lower()
    if len(email) > 200 or not EMAIL_RE.match(email):
        code = "email_invalido" if field == "email" else f"{field}_invalido"
        raise invalid(422, code, "Informe um e-mail válido, como nome@exemplo.com.")
    return email


def check_password(password: str) -> str:
    if not (PASSWORD_MIN <= len(password) <= PASSWORD_MAX) or not re.search(r"[A-Za-z]", password) \
            or not re.search(r"\d", password):
        raise invalid(422, "senha_fraca", "A senha precisa ter pelo menos 8 caracteres, com letras e números.")
    return password


def check_grade(grade: int | None) -> int:
    if grade is None or not GRADE_MIN <= grade <= GRADE_MAX:
        raise invalid(422, "ano_invalido", "Escolha o ano escolar, do 1º ao 9º.")
    return grade


def check_birth(value: str | None, role: Role, today: date | None = None) -> date:
    """Data de nascimento obrigatória e coerente com o cargo (18+ para cargos de adulto)."""
    try:
        return check_birth_date(parse_birth_date(value), role.value, today or local_date(utcnow()))
    except BirthDateError as exc:
        raise invalid(422, exc.code, str(exc)) from None


def _email_conflict() -> HTTPException:
    return invalid(409, "email_em_uso", "Já existe uma conta com este e-mail.")


def ensure_email_free(db: Session, email: str) -> None:
    if db.scalar(select(User.id).where(User.email == email)):
        raise _email_conflict()


def find_guardian(db: Session, guardian_email: str) -> User:
    email = clean_email(guardian_email, field="responsavel")
    guardian = db.scalar(select(User).where(User.email == email, User.role == Role.RESPONSAVEL.value))
    if guardian is None:
        raise invalid(422, "responsavel_nao_encontrado",
                      "Não há responsável cadastrado com esse e-mail. O responsável cria a conta dele primeiro.")
    return guardian


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:  # cadastro simultâneo com o mesmo e-mail
        db.rollback()
        raise _email_conflict() from None


def create_user(db: Session, *, name: str, email: str, password: str, role: Role, birth_date: str | None,
                school_id: str | None = None) -> User:
    name, email = clean_name(name), clean_email(email)
    birth = check_birth(birth_date, role)
    check_password(password)
    ensure_email_free(db, email)
    user = User(email=email, name=name, role=role.value, password_hash=hash_password(password), school_id=school_id,
                birth_date=birth)
    db.add(user)
    _commit(db)
    return user


def create_student(db: Session, *, name: str, email: str, password: str, grade: int | None,
                   guardian_email: str, birth_date: str | None, school_id: str | None = None) -> StudentProfile:
    name, email = clean_name(name), clean_email(email)
    birth = check_birth(birth_date, Role.ALUNO)
    check_password(password)
    grade = check_grade(grade)
    guardian = find_guardian(db, guardian_email)
    ensure_email_free(db, email)
    student = User(email=email, name=name, role=Role.ALUNO.value, password_hash=hash_password(password),
                   school_id=school_id, birth_date=birth)
    db.add(student)
    db.flush()
    profile = StudentProfile(user_id=student.id, guardian_id=guardian.id, grade=grade)
    db.add(profile)
    _commit(db)
    return profile
