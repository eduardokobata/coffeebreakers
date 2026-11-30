"""Portão de consentimento e hierarquia de contas.

A conta do responsável fica acima da conta da criança, inclusive quando uma
escola adota o app. Sem consentimento ativo os dados da criança não são
tratados (respostas, BKT, nivelamento, relatórios) e ela não entra em turmas.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

# Não há limite pedagógico de alunos por turma; 150 é só o teto técnico de uma lista.
MAX_CLASS_SIZE = 150


class ConsentRequired(PermissionError):
    code = "consentimento_necessario"

    def __init__(self, student_id: str):
        super().__init__(
            f"o responsável pelo aluno {student_id} ainda não registrou consentimento"
        )
        self.student_id = student_id


class NotGuardian(PermissionError):
    code = "nao_e_responsavel"


class EnrollmentError(ValueError):
    code = "matricula_invalida"


@dataclass(frozen=True)
class ConsentRecord:
    guardian_id: str
    student_id: str
    granted_at: datetime
    revoked_at: datetime | None = None


def has_active_consent(
    records: Iterable[ConsentRecord], student_id: str, guardian_id: str
) -> bool:
    """O registro mais recente do responsável da criança decide."""
    mine = [r for r in records if r.student_id == student_id and r.guardian_id == guardian_id]
    if not mine:
        return False
    latest = max(mine, key=lambda r: r.granted_at)
    return latest.revoked_at is None


def require_consent(records: Iterable[ConsentRecord], student_id: str, guardian_id: str) -> None:
    if not has_active_consent(records, student_id, guardian_id):
        raise ConsentRequired(student_id)


def require_guardian_of(actor_id: str, student_guardian_id: str) -> None:
    if actor_id != student_guardian_id:
        raise NotGuardian("apenas o responsável da criança pode fazer isso")


def check_enrollment(
    student_id: str, consented: bool, current_members: Iterable[str], max_size: int = MAX_CLASS_SIZE
) -> None:
    members = set(current_members)
    if not consented:
        raise ConsentRequired(student_id)
    if student_id in members:
        raise EnrollmentError("o aluno já está nesta turma")
    if len(members) >= max_size:
        raise EnrollmentError(f"a turma chegou a {max_size} alunos, o máximo que o sistema comporta")
