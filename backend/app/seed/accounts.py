"""Contas de exemplo (todas fictícias). Senha de todas: demo123."""

import zlib
from dataclasses import dataclass
from datetime import date

DEMO_PASSWORD = "demo123"
SCHOOL_ID = "escola-demo"
SCHOOL_NAME = "Escola Municipal Jardim das Palmeiras (fictícia)"


@dataclass(frozen=True)
class StaffDef:
    id: str
    email: str
    name: str
    role: str
    school: bool = True
    note: str = ""


@dataclass(frozen=True)
class FamilyStudentDef:
    id: str
    email: str
    name: str
    grade: int
    consent: bool
    placement_done: bool
    class_id: str | None
    note: str
    ability: tuple[float, float] = (0.6, 0.6)  # (matemática, português) para a simulação
    weak_nodes: tuple[str, ...] = ()
    highlight: str = ""  # cenário de demonstração em destaque (vira etiqueta na tela de login)


@dataclass(frozen=True)
class GuardianDef:
    id: str
    email: str
    name: str
    children: tuple[FamilyStudentDef, ...]


STAFF = [
    StaffDef("admin-carla", "admin@escola.demo", "Carla Mendes", "admin_escola",
             note="Turmas, alunos e professores da escola."),
    StaffDef("prof-ana", "prof.ana@escola.demo", "Ana Ribeiro", "professor",
             note="Matemática e Português no 6º A e no 7º B."),
]

CLASSES = [
    ("turma-6a", "6º A", 6, "prof-ana"),
    ("turma-7b", "7º B", 7, "prof-ana"),
]

FAMILIES = [
    GuardianDef(
        "resp-maria", "maria@familia.demo", "Maria Souza",
        (
            FamilyStudentDef(
                "aluno-lucas", "lucas@aluno.demo", "Lucas Souza", 7, True, True, "turma-7b",
                "Tem dificuldade em equações por causa de frações e está revisando a base.",
                ability=(0.62, 0.74), weak_nodes=("EF06MA07", "EF06MA10"), highlight="Revisão aberta",
            ),
            FamilyStudentDef(
                "aluno-bia", "bia@aluno.demo", "Beatriz Souza", 6, True, False, None,
                "Primeiro acesso: começa pelo teste de nivelamento.",
            ),
        ),
    ),
    GuardianDef(
        "resp-joao", "joao@familia.demo", "João Lima",
        (
            FamilyStudentDef(
                "aluno-pedro", "pedro@aluno.demo", "Pedro Lima", 6, False, False, None,
                "Só pode estudar depois que o responsável autorizar.",
            ),
        ),
    ),
    GuardianDef(
        "resp-rita", "rita@familia.demo", "Rita Campos",
        (
            FamilyStudentDef(
                "aluno-rafa", "rafa@aluno.demo", "Rafael Campos", 9, True, True, None,
                "Estuda por conta própria, com três semanas de histórico.",
                ability=(0.78, 0.55), weak_nodes=("EF07LP06",), highlight="Estuda sem escola",
            ),
        ),
    ),
]

# Alunos sintéticos das turmas (cada um com um responsável que já consentiu)
CLASS_STUDENTS = {
    "turma-6a": [
        ("Ana Clara Pereira", 0.72, 0.80), ("Bruno Costa", 0.45, 0.60), ("Camila Rocha", 0.66, 0.52),
        ("Davi Martins", 0.38, 0.47), ("Eduarda Nunes", 0.81, 0.77), ("Felipe Araújo", 0.55, 0.68),
        ("Gabriela Freitas", 0.60, 0.42), ("Heitor Barbosa", 0.50, 0.58), ("Isabela Dias", 0.70, 0.71),
        ("João Victor Moura", 0.42, 0.66),
    ],
    "turma-7b": [
        ("Larissa Cardoso", 0.68, 0.73), ("Mateus Teixeira", 0.47, 0.51), ("Nicole Ramos", 0.75, 0.62),
        ("Otávio Pinto", 0.36, 0.55), ("Paula Moreira", 0.59, 0.79), ("Rafaela Gomes", 0.64, 0.48),
        ("Samuel Duarte", 0.52, 0.60),
    ],
}

# Fraquezas comuns da turma (para o painel do professor mostrar lacunas recorrentes)
CLASS_WEAK_NODES = {
    "turma-6a": ("EF06MA07", "EF67LP33"),
    "turma-7b": ("EF06MA10", "EF07LP06"),
}


def demo_birth_date(user_id: str, role: str, grade: int | None = None, today: date | None = None) -> date:
    """Data de nascimento fictícia e estável por conta: adultos entre 28 e 55 anos; aluno com a idade do ano escolar."""
    today = today or date.today()
    h = zlib.crc32(user_id.encode())
    month, day = 1 + h % 12, 1 + (h // 12) % 28
    if role == "aluno":
        # 1º ano ≈ 6 anos; nascido antes de abril completa a idade cedo no ano letivo
        age = (grade or 6) + 5 + (1 if month > 3 else 0)
    else:
        age = 28 + (h // 336) % 28
    return date(today.year - age, month, day)
