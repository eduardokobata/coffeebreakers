"""Agente de diagnóstico (código puro).

Após um erro ou queda abaixo de 50%, testa primeiro os pré-requisitos diretos do
nó (que podem estar em outros capítulos/seções) e desce apenas por onde eles
falham, até achar a lacuna real. Pré-requisitos com domínio alto são pulados e
há um teto de questões por diagnóstico, para não parecer uma prova.

O resultado vira uma curta "seção de revisão" que sobe de volta pelos
pré-requisitos, de baixo para cima, até o nó original.

A classe é uma máquina de estados passo a passo: a API pede `next_probe()`,
apresenta uma questão daquele nó e devolve o resultado em `record()`.
"""

from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from app.domain import APPROVAL_THRESHOLD, REMEDIATION_THRESHOLD
from app.domain.graph import KnowledgeGraph
from app.domain.weights import SkillTag, investigation_order


@dataclass(frozen=True)
class DiagnosisConfig:
    max_questions: int = 6
    max_depth: int = 3
    skip_threshold: float = APPROVAL_THRESHOLD
    fail_threshold: float = REMEDIATION_THRESHOLD


@dataclass(frozen=True)
class ReviewStep:
    node_id: str
    kind: str  # "revisao" (lacuna encontrada) | "retorno" (nó original)


@dataclass(frozen=True)
class DiagnosisResult:
    target: str
    gaps: list[str]
    skipped: list[str]
    probes: list[tuple[str, bool]]
    review: list[ReviewStep]
    # Vínculos (lacuna -> nó que dependia dela) que explicam o erro; o mantenedor do
    # grafo reforça esses vínculos na camada pessoal do aluno.
    gap_edges: list[tuple[str, str]] = field(default_factory=list)


def should_trigger(correct: bool, mastery_after: float) -> bool:
    return (not correct) or mastery_after < REMEDIATION_THRESHOLD


def diagnosis_target(
    tags: Sequence[SkillTag], correct: bool, masteries_after: Mapping[str, float]
) -> str | None:
    """Qual nó investigar depois de uma resposta.

    Erro -> habilidade de maior peso primeiro. Acerto -> só se algum nó marcado
    ficou abaixo do limite de remediação.
    """
    order = investigation_order(tags)
    if not correct:
        return order[0]
    for node_id in order:
        if masteries_after.get(node_id, 1.0) < REMEDIATION_THRESHOLD:
            return node_id
    return None


@dataclass
class Diagnosis:
    graph: KnowledgeGraph
    target: str
    masteries: dict[str, float]
    config: DiagnosisConfig = field(default_factory=DiagnosisConfig)
    edge_weights: Mapping[tuple[str, str], float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.masteries = dict(self.masteries)
        self._queue: deque[tuple[str, int]] = deque()
        self._parent: dict[str, str] = {}
        self._visited: set[str] = {self.target}
        self._pending: tuple[str, int] | None = None
        self.probes: list[tuple[str, bool]] = []
        self.gaps: list[str] = []
        self.skipped: list[str] = []
        self._enqueue_prereqs(self.target, depth=1)

    def _ordered_prereqs(self, node_id: str) -> list[str]:
        # Camada pessoal primeiro (vínculos que mais causaram lacunas para este
        # aluno), depois o pré-requisito mais fraco.
        return sorted(
            self.graph.prerequisites(node_id),
            key=lambda p: (
                -self.edge_weights.get((p, node_id), 1.0),
                self.masteries.get(p, 0.0),
                self.graph.topo_index(p),
            ),
        )

    def _enqueue_prereqs(self, node_id: str, depth: int) -> None:
        if depth > self.config.max_depth:
            return
        for p in self._ordered_prereqs(node_id):
            if p not in self._visited:
                self._visited.add(p)
                self._parent[p] = node_id
                self._queue.append((p, depth))

    @property
    def questions_left(self) -> int:
        return self.config.max_questions - len(self.probes)

    def next_probe(self) -> str | None:
        if self._pending:
            return self._pending[0]
        while self._queue and self.questions_left > 0:
            node_id, depth = self._queue.popleft()
            if self.masteries.get(node_id, 0.0) >= self.config.skip_threshold:
                self.skipped.append(node_id)
                continue
            self._pending = (node_id, depth)
            return node_id
        return None

    def record(self, node_id: str, correct: bool, mastery_after: float | None = None) -> None:
        if not self._pending or self._pending[0] != node_id:
            raise ValueError(f"nenhuma investigação pendente para {node_id}")
        _, depth = self._pending
        self._pending = None
        if mastery_after is not None:
            self.masteries[node_id] = mastery_after
        self.probes.append((node_id, correct))
        failed = (not correct) or self.masteries.get(node_id, 0.0) < self.config.fail_threshold
        if failed:
            self.gaps.append(node_id)
            self._enqueue_prereqs(node_id, depth + 1)

    @property
    def finished(self) -> bool:
        return self._pending is None and self.next_probe() is None

    def result(self) -> DiagnosisResult:
        # Sobe de volta: lacunas em ordem topológica (pré-requisitos antes) e o
        # nó original por último.
        ordered = sorted(set(self.gaps), key=self.graph.topo_index)
        review = [ReviewStep(n, "revisao") for n in ordered]
        review.append(ReviewStep(self.target, "retorno"))
        return DiagnosisResult(
            target=self.target,
            gaps=list(self.gaps),
            skipped=list(self.skipped),
            probes=list(self.probes),
            review=review,
            gap_edges=[(g, self._parent[g]) for g in self.gaps],
        )


def run_diagnosis(
    graph: KnowledgeGraph,
    target: str,
    masteries: Mapping[str, float],
    answer: Callable[[str], bool],
    config: DiagnosisConfig | None = None,
    edge_weights: Mapping[tuple[str, str], float] | None = None,
) -> DiagnosisResult:
    """Executa o diagnóstico inteiro com uma função que responde cada sonda (útil em testes/simulação)."""
    diag = Diagnosis(graph, target, dict(masteries), config or DiagnosisConfig(), edge_weights or {})
    while (node := diag.next_probe()) is not None:
        diag.record(node, answer(node))
    return diag.result()
