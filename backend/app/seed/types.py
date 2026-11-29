"""Formatos compactos para escrever o seed à mão."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ChapterDef:
    id: str
    discipline: str
    title: str
    order: int
    bncc_level: str


@dataclass(frozen=True)
class SectionDef:
    id: str
    chapter_id: str
    title: str
    order: int
    campo: str | None = None


@dataclass(frozen=True)
class NodeDef:
    id: str
    section_id: str
    title: str
    grade: int
    description: str
    terms: tuple[str, ...]  # termos do corpus autorizado (ancoragem)
    explanation: str  # variante "padrão", aprovada
    example: str | None = None  # exemplo resolvido, aprovado
    grade_max: int | None = None
    order: int = 0
    mapping_status: str = "validado"
    p_init: float = 0.2


@dataclass(frozen=True)
class QuestionDef:
    id: str
    skills: tuple[tuple[str, int], ...]  # (nó, peso 1|2) — o primeiro é a habilidade principal
    difficulty: int
    stem: str
    answer: str
    options: tuple[str, ...] | None = None  # None -> resposta numérica
    solution: str | None = None
    source: str = "Autoral (estilo SAEB) — seed sintético"


@dataclass(frozen=True)
class ExtraContentDef:
    node_id: str
    variant: str
    body: str
    trust: str = "aprovado"
    generated_by: str = "curadoria"


@dataclass
class DisciplineSeed:
    chapters: list[ChapterDef]
    sections: list[SectionDef]
    nodes: list[NodeDef]
    edges: list[tuple[str, str]]
    questions: list[QuestionDef] = field(default_factory=list)
    extra_content: list[ExtraContentDef] = field(default_factory=list)


def q(id, skills, difficulty, stem, answer, options=None, solution=None, source=None) -> QuestionDef:
    if isinstance(skills, str):
        skills = ((skills, 1),)
    kwargs = {"source": source} if source else {}
    return QuestionDef(id, tuple(skills), difficulty, stem, answer, tuple(options) if options else None, solution, **kwargs)
