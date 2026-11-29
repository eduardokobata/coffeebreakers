"""Contas de exemplo (todas fictícias). Senha de todas: demo123."""

from dataclasses import dataclass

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


@dataclass(frozen=True)
class GuardianDef:
    id: str
    email: str
    name: str
    children: tuple[FamilyStudentDef, ...]


STAFF = [
    StaffDef("admin-carla", "admin@escola.demo", "Carla Mendes", "admin_escola",
             note="Administradora da escola: monta as turmas (sem códigos de entrada)."),
    StaffDef("prof-ana", "prof.ana@escola.demo", "Ana Ribeiro", "professor",
             note="Professora de Matemática e Português das turmas 6º A e 7º B."),
    StaffDef("revisor-paulo", "revisor@equipe.demo", "Paulo Nogueira", "revisor", school=False,
             note="Educador da equipe: revisa conteúdo gerado e propostas de vínculos."),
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
                "7º ano, com consentimento e histórico: errou equações por causa de frações e tem uma revisão aberta.",
                ability=(0.62, 0.74), weak_nodes=("EF06MA07", "EF06MA10"),
            ),
            FamilyStudentDef(
                "aluno-bia", "bia@aluno.demo", "Beatriz Souza", 6, True, False, None,
                "6º ano, com consentimento, conta nova: começa pelo teste de nivelamento.",
            ),
        ),
    ),
    GuardianDef(
        "resp-joao", "joao@familia.demo", "João Lima",
        (
            FamilyStudentDef(
                "aluno-pedro", "pedro@aluno.demo", "Pedro Lima", 6, False, False, None,
                "6º ano SEM consentimento: não estuda nem pode entrar em turma até o responsável consentir.",
            ),
        ),
    ),
    GuardianDef(
        "resp-rita", "rita@familia.demo", "Rita Campos",
        (
            FamilyStudentDef(
                "aluno-rafa", "rafa@aluno.demo", "Rafael Campos", 9, True, True, None,
                "9º ano, estuda sozinho (sem escola), com histórico.",
                ability=(0.78, 0.55), weak_nodes=("EF07LP06",),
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
