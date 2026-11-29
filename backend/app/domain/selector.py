"""Seletor de conteúdo (parte determinística).

Escolhe o próximo nó, o nível da questão, a profundidade da explicação e,
entre os itens de conteúdo disponíveis, o mais confiável.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum

from app.domain.graph import KnowledgeGraph
from app.domain.node_state import NodeEvaluation, NodeState

DIFFICULTY_MIN = 1
DIFFICULTY_MAX = 5
# Regra de cobertura: um nó só é lançado com questões em pelo menos 3 níveis.
MIN_DIFFICULTY_LEVELS = 3


class TrustLevel(str, Enum):
    APROVADO = "aprovado"
    GERADO_VALIDADO = "gerado_validado"
    GERADO_NAO_VALIDADO = "gerado_nao_validado"
    PROFESSOR = "professor"
    REJEITADO = "rejeitado"


TRUST_LABELS = {
    TrustLevel.APROVADO: "Aprovado",
    TrustLevel.GERADO_VALIDADO: "Gerado por IA e validado por um profissional",
    TrustLevel.GERADO_NAO_VALIDADO: "Gerado por IA, pode conter erros",
    TrustLevel.PROFESSOR: "Conteúdo do professor",
}

_TRUST_RANK = {
    TrustLevel.APROVADO: 0,
    TrustLevel.GERADO_VALIDADO: 1,
    TrustLevel.PROFESSOR: 1,
    TrustLevel.GERADO_NAO_VALIDADO: 2,
}


class ExplanationVariant(str, Enum):
    CURTA = "curta"
    PADRAO = "padrao"
    APROFUNDADA = "aprofundada"


def clamp_difficulty(level: int) -> int:
    return max(DIFFICULTY_MIN, min(DIFFICULTY_MAX, level))


def target_difficulty(mastery: float, recent_results: Sequence[bool] = ()) -> int:
    """Nível alvo pelo domínio, calibrado pela facilidade recente do aluno no nó."""
    base = clamp_difficulty(1 + int(mastery * 5))  # 0-0,2 ->1 ... 0,8-1 ->5
    recent = list(recent_results)[-3:]
    if len(recent) == 3 and all(recent):
        base += 1
    elif len(recent) >= 2 and not any(recent[-2:]):
        base -= 1
    return clamp_difficulty(base)


@dataclass(frozen=True)
class QuestionCandidate:
    id: str
    difficulty: int
    times_seen: int = 0


def choose_question(candidates: Sequence[QuestionCandidate], target: int) -> QuestionCandidate | None:
    if not candidates:
        return None
    return min(
        candidates,
        key=lambda q: (q.times_seen > 0, abs(q.difficulty - target), q.times_seen, q.id),
    )


def explanation_variant(mastery: float, state: NodeState | None = None) -> ExplanationVariant:
    if state == NodeState.EM_REMEDIACAO or mastery < 0.4:
        return ExplanationVariant.APROFUNDADA
    if mastery < 0.7:
        return ExplanationVariant.PADRAO
    return ExplanationVariant.CURTA


@dataclass(frozen=True)
class ContentCandidate:
    id: str
    variant: ExplanationVariant
    trust: TrustLevel


def choose_content(
    items: Sequence[ContentCandidate], variant: ExplanationVariant
) -> ContentCandidate | None:
    """O item mais confiável da variante pedida; se não houver, o mais confiável de qualquer variante."""
    usable = [i for i in items if i.trust != TrustLevel.REJEITADO]
    same = [i for i in usable if i.variant == variant]
    pool = same or usable
    if not pool:
        return None
    return min(pool, key=lambda i: (_TRUST_RANK[i.trust], i.id))


@dataclass(frozen=True)
class CoverageStatus:
    levels: tuple[int, ...]
    launchable: bool


def coverage(difficulties_by_node: Mapping[str, Sequence[int]]) -> dict[str, CoverageStatus]:
    out = {}
    for node_id, diffs in difficulties_by_node.items():
        levels = tuple(sorted(set(diffs)))
        out[node_id] = CoverageStatus(levels, len(levels) >= MIN_DIFFICULTY_LEVELS)
    return out


_STUDY_PRIORITY = {
    NodeState.EM_REMEDIACAO: 0,
    NodeState.CONCLUIDO_ENFRAQUECENDO: 1,
    NodeState.EM_ANDAMENTO: 2,
}


def next_node_to_study(
    graph: KnowledgeGraph,
    evaluations: Mapping[str, NodeEvaluation],
    discipline: str | None = None,
    personal_order: Mapping[str, float] | None = None,
) -> str | None:
    """Remediação primeiro, depois nós enfraquecendo, depois o próximo nó em andamento.

    `personal_order` (camada pessoal) desempata dentro de cada grupo; menor vem antes.
    """
    personal_order = personal_order or {}
    candidates = [
        n
        for n, ev in evaluations.items()
        if ev.state in _STUDY_PRIORITY and (discipline is None or graph.discipline_of(n) == discipline)
    ]
    if not candidates:
        return None
    return min(
        candidates,
        key=lambda n: (
            _STUDY_PRIORITY[evaluations[n].state],
            personal_order.get(n, 0.0),
            graph.topo_index(n),
        ),
    )
