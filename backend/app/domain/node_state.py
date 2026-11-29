"""Estados de um nó para um aluno.

Regras (seção 4 do design):
- bloqueado até todos os pré-requisitos chegarem a 80%; depois de liberado,
  só volta a bloquear se algum pré-requisito cair abaixo de 50%;
- concluído com domínio >= 80%;
- concluído mas enfraquecendo: já concluído e agora entre 50% e 80%;
- em remediação: abaixo de 50% quando há evidência (já concluído antes ou
  tentativas suficientes); um nó recém-aberto com domínio inicial baixo está
  apenas em andamento.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum

from app.domain import APPROVAL_THRESHOLD, REMEDIATION_THRESHOLD
from app.domain.graph import KnowledgeGraph

MIN_EVIDENCE_ATTEMPTS = 3


class NodeState(str, Enum):
    BLOQUEADO = "bloqueado"
    EM_ANDAMENTO = "em_andamento"
    CONCLUIDO = "concluido"
    CONCLUIDO_ENFRAQUECENDO = "concluido_enfraquecendo"
    EM_REMEDIACAO = "em_remediacao"


@dataclass(frozen=True)
class NodeProgress:
    mastery: float
    attempts: int = 0
    ever_completed: bool = False
    unlocked: bool = False  # flag persistente da camada pessoal
    provisional: bool = False


@dataclass(frozen=True)
class NodeEvaluation:
    state: NodeState
    unlocked: bool
    ever_completed: bool
    provisional: bool


def evaluate(progress: NodeProgress, prereq_masteries: Iterable[float]) -> NodeEvaluation:
    prereqs = list(prereq_masteries)
    unlocked = progress.unlocked or all(m >= APPROVAL_THRESHOLD for m in prereqs)
    relocked = any(m < REMEDIATION_THRESHOLD for m in prereqs)
    m = progress.mastery
    ever_completed = progress.ever_completed or m >= APPROVAL_THRESHOLD
    provisional = progress.provisional and m >= APPROVAL_THRESHOLD

    if not unlocked or relocked:
        state = NodeState.BLOQUEADO
    elif m >= APPROVAL_THRESHOLD:
        state = NodeState.CONCLUIDO
    elif m < REMEDIATION_THRESHOLD and (
        progress.ever_completed or progress.attempts >= MIN_EVIDENCE_ATTEMPTS
    ):
        state = NodeState.EM_REMEDIACAO
    elif progress.ever_completed:
        state = NodeState.CONCLUIDO_ENFRAQUECENDO
    else:
        state = NodeState.EM_ANDAMENTO
    return NodeEvaluation(state, unlocked, ever_completed, provisional)


def evaluate_all(
    graph: KnowledgeGraph,
    progress: Mapping[str, NodeProgress],
    default_mastery: Mapping[str, float] | None = None,
) -> dict[str, NodeEvaluation]:
    """Avalia todos os nós. Nós sem progresso usam o domínio padrão (p_init) ou 0."""
    default_mastery = default_mastery or {}

    def get(node_id: str) -> NodeProgress:
        return progress.get(node_id) or NodeProgress(mastery=default_mastery.get(node_id, 0.0))

    return {
        n: evaluate(get(n), (get(p).mastery for p in graph.prerequisites(n)))
        for n in graph.topological_order()
    }


def is_completed(state: NodeState) -> bool:
    return state in (NodeState.CONCLUIDO, NodeState.CONCLUIDO_ENFRAQUECENDO)
