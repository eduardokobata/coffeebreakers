"""Interface única para tudo que usa LLM/OCR.

A lógica de negócio é código determinístico; o LLM só entra onde linguagem ou
julgamento são necessários (seção 9 do design) e sempre passa por verificação
antes de chegar a uma criança. Questões geradas são só RASCUNHOS para a
curadoria: passam pela verificação por código e só entram no banco depois de
aprovadas por um educador (nada gerado é usado com aluno antes disso).
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class NodeContext:
    node_id: str
    title: str
    description: str
    discipline: str
    terms: tuple[str, ...]
    approved_text: str  # variante aprovada (base de ancoragem)
    example: str | None = None
    grade: int = 0


@dataclass(frozen=True)
class DraftItem:
    """Questão lida de um arquivo do professor. Nunca traz gabarito: quem informa é o professor."""

    stem: str
    kind: str  # multipla_escolha | numerica
    options: tuple[str, ...] | None = None


@dataclass(frozen=True)
class QuestionDraft:
    """Rascunho de questão para o banco curado. O gabarito sugerido é conferido por código e por um educador."""

    stem: str
    kind: str  # multipla_escolha | numerica
    options: tuple[str, ...] | None
    answer: str
    solution: str
    difficulty: int  # 1..5


@dataclass(frozen=True)
class LinkProposal:
    prerequisite: str
    dependent: str
    rationale: str


@dataclass(frozen=True)
class TutorContext:
    """Tudo o que o tutor pode usar: a questão que o aluno errou, a resposta dele e o conteúdo aprovado do nó."""

    node: NodeContext
    stem: str
    options: tuple[str, ...] | None
    expected: str
    solution: str | None
    student_response: str | None


@dataclass(frozen=True)
class TutorTurn:
    role: str  # aluno | tutor
    text: str


class LLMUnavailable(RuntimeError):
    """O provedor não respondeu (rede, limite, recusa). Quem chama usa a alternativa segura."""


class LLMProvider(Protocol):
    name: str

    def write_report(self, facts: dict, audience: str, reference: str) -> str:
        """Texto do relatório para o público, usando SÓ os fatos (o validador confere depois)."""
        ...

    def structure_homework(self, text: str) -> list[DraftItem]:
        """Separa o texto do OCR em questões e alternativas (sem gabarito)."""
        ...

    def propose_links(self, nodes: list[NodeContext], existing: set[tuple[str, str]]) -> list[LinkProposal]:
        """Primeiras propostas de vínculos de pré-requisito, para revisão de educadores."""
        ...

    def generate_explanation(self, node: NodeContext, variant: str) -> str:
        """Explicação na variante pedida (curta | aprofundada), ancorada no texto aprovado."""
        ...

    def generate_questions(self, node: NodeContext, count: int, difficulty: int | None,
                           examples: list[str]) -> list[QuestionDraft]:
        """Rascunhos de questões para a habilidade (para revisão; nunca vão direto ao aluno)."""
        ...

    def tutor_reply(self, ctx: TutorContext, history: list[TutorTurn], message: str) -> str:
        """Resposta do tira-dúvidas pós-erro, ancorada na questão e no conteúdo aprovado (conferida depois)."""
        ...
