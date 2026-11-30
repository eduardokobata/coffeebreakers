"""Teste de nivelamento (início a frio).

Começa nos nós do ano escolar do aluno, alterna as disciplinas, sobe para os
dependentes quando o aluno acerta e desce para os pré-requisitos quando erra.
No fim, as respostas viram estimativas iniciais do BKT, todas de baixa
confiança; nós acima de 80% ficam provisoriamente concluídos.

Nós não testados recebem estimativa por propagação no grafo: quem domina um nó
provavelmente domina seus pré-requisitos; quem não domina um nó provavelmente
não domina o que depende dele.
"""

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field

from app.domain import APPROVAL_THRESHOLD, REMEDIATION_THRESHOLD
from app.domain.bkt import BKTParams, Confidence, MasteryEstimate, posterior
from app.domain.graph import KnowledgeGraph

MIN_TOTAL = 30
MAX_TOTAL = 40
# Prior neutro: uma resposta certa leva a ~82%, uma errada a ~11%.
PLACEMENT_PRIOR = 0.5
# Quanto da estimativa de um nó dominado é herdada pelos seus pré-requisitos.
PROPAGATION_DISCOUNT = 0.95


@dataclass(frozen=True)
class PlacementConfig:
    total_questions: int = 32
    quick: bool = False  # modo demo: permite menos que 30 questões

    def __post_init__(self) -> None:
        if not self.quick and not MIN_TOTAL <= self.total_questions <= MAX_TOTAL:
            raise ValueError(f"o nivelamento tem entre {MIN_TOTAL} e {MAX_TOTAL} questões")
        if self.total_questions < 1:
            raise ValueError("o nivelamento precisa de ao menos 1 questão")


@dataclass
class Placement:
    graph: KnowledgeGraph
    grade: int
    config: PlacementConfig = field(default_factory=PlacementConfig)
    disciplines: list[str] | None = None

    def __post_init__(self) -> None:
        self.disciplines = self.disciplines or self.graph.disciplines()
        self.answers: list[tuple[str, bool]] = []
        self._queued: set[str] = set()
        self._queues: dict[str, deque[str]] = {}
        for d in self.disciplines:
            nodes = self.graph.nodes_in(d)
            start = [n for n in nodes if self._distance(n) == 0]
            if not start:  # ano sem nós nesta disciplina: começa pelo ano mais próximo
                start = [min(nodes, key=self._distance)]
            self._queues[d] = deque()
            for n in start:
                self._push(d, n)
        self._turn = 0
        self._pending: str | None = None

    def _distance(self, node_id: str) -> int:
        return self.graph.nodes[node_id].grade_distance(self.grade)

    def _push(self, discipline: str, node_id: str, front: bool = False) -> None:
        if node_id in self._queued:
            return
        self._queued.add(node_id)
        (self._queues[discipline].appendleft if front else self._queues[discipline].append)(node_id)

    def _refill(self, discipline: str) -> None:
        """Fila vazia: completa com os nós não visitados mais próximos do ano do aluno."""
        rest = [n for n in self.graph.nodes_in(discipline) if n not in self._queued]
        rest.sort(key=lambda n: (self._distance(n), self.graph.topo_index(n)))
        if rest:
            self._push(discipline, rest[0])

    @property
    def finished(self) -> bool:
        return self._pending is None and len(self.answers) >= self.config.total_questions

    def next_node(self) -> str | None:
        if self._pending:
            return self._pending
        if len(self.answers) >= self.config.total_questions:
            return None
        for _ in range(len(self.disciplines)):
            d = self.disciplines[self._turn % len(self.disciplines)]
            self._turn += 1
            if not self._queues[d]:
                self._refill(d)
            if self._queues[d]:
                self._pending = self._queues[d].popleft()
                return self._pending
        return None  # todos os nós já foram testados

    def record(self, node_id: str, correct: bool) -> None:
        if node_id != self._pending:
            raise ValueError(f"o nó {node_id} não é a questão atual do nivelamento")
        self._pending = None
        self.answers.append((node_id, correct))
        d = self.graph.discipline_of(node_id)
        if correct:
            for dep in sorted(self.graph.dependents(node_id), key=self.graph.topo_index):
                self._push(d, dep)
        else:
            for pre in sorted(self.graph.prerequisites(node_id), key=self.graph.topo_index):
                self._push(d, pre, front=True)

    def skip(self, node_id: str) -> None:
        """Descarta o nó atual sem resposta (ex.: canal sem questão compatível).

        O nó continua marcado como visitado, então não volta à fila; como não entra em
        ``answers``, não consome o total de questões nem vira evidência para o BKT.
        """
        if node_id != self._pending:
            raise ValueError(f"o nó {node_id} não é a questão atual do nivelamento")
        self._pending = None

    def estimates(self, params_by_node: Mapping[str, BKTParams] | None = None) -> dict[str, MasteryEstimate]:
        return estimate_from_answers(self.graph, self.answers, params_by_node or {})


def estimate_from_answers(
    graph: KnowledgeGraph,
    answers: list[tuple[str, bool]],
    params_by_node: Mapping[str, BKTParams],
) -> dict[str, MasteryEstimate]:
    tested: dict[str, float] = {}
    for node_id, correct in answers:
        params = params_by_node.get(node_id, BKTParams())
        # Avaliação, não prática: só o posterior, sem transição de aprendizado.
        tested[node_id] = posterior(tested.get(node_id, PLACEMENT_PRIOR), correct, params)

    inferred: dict[str, float] = {}
    for node_id, p in tested.items():
        if p >= APPROVAL_THRESHOLD:
            for anc in graph.ancestors(node_id):
                if anc not in tested:
                    inferred[anc] = max(inferred.get(anc, 0.0), p * PROPAGATION_DISCOUNT)
    for node_id, p in tested.items():
        if p < REMEDIATION_THRESHOLD:
            for desc in graph.descendants(node_id):
                if desc not in tested:
                    inferred[desc] = min(inferred.get(desc, 1.0), p)

    out: dict[str, MasteryEstimate] = {}
    for node_id, p in {**inferred, **tested}.items():
        out[node_id] = MasteryEstimate(
            p=p,
            confidence=Confidence.BAIXA,
            observations=0,
            provisional=p >= APPROVAL_THRESHOLD,
        )
    return out
