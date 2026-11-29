"""Grafo de conhecimento BNCC: Capítulo -> Seção -> Nó, por disciplina.

A hierarquia é uma árvore (para exibição), mas os pré-requisitos formam uma rede:
podem ligar nós de seções e capítulos diferentes da mesma disciplina. Vínculos
entre disciplinas e ciclos são rejeitados.
"""

from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass, field


class GraphError(ValueError):
    pass


@dataclass(frozen=True)
class Chapter:
    id: str
    discipline: str
    title: str
    order: int = 0


@dataclass(frozen=True)
class Section:
    id: str
    chapter_id: str
    title: str
    order: int = 0


@dataclass(frozen=True)
class Node:
    id: str  # código BNCC, ex.: EF06MA01
    section_id: str
    title: str
    grade: int  # primeiro ano escolar da habilidade (6..9)
    order: int = 0
    grade_max: int | None = None  # habilidades de faixa (ex.: EF69LP = 6º ao 9º)

    @property
    def last_grade(self) -> int:
        return self.grade_max or self.grade

    def grade_distance(self, grade: int) -> int:
        if self.grade <= grade <= self.last_grade:
            return 0
        return min(abs(self.grade - grade), abs(self.last_grade - grade))


@dataclass(frozen=True)
class Edge:
    prerequisite: str
    dependent: str


@dataclass
class KnowledgeGraph:
    chapters: dict[str, Chapter] = field(default_factory=dict)
    sections: dict[str, Section] = field(default_factory=dict)
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)

    @classmethod
    def build(
        cls,
        chapters: Iterable[Chapter],
        sections: Iterable[Section],
        nodes: Iterable[Node],
        edges: Iterable[Edge],
    ) -> "KnowledgeGraph":
        graph = cls()
        for ch in chapters:
            if ch.id in graph.chapters:
                raise GraphError(f"capítulo duplicado: {ch.id}")
            graph.chapters[ch.id] = ch
        for sec in sections:
            if sec.chapter_id not in graph.chapters:
                raise GraphError(f"seção {sec.id} aponta para capítulo inexistente {sec.chapter_id}")
            if sec.id in graph.sections:
                raise GraphError(f"seção duplicada: {sec.id}")
            graph.sections[sec.id] = sec
        for node in nodes:
            if node.section_id not in graph.sections:
                raise GraphError(f"nó {node.id} aponta para seção inexistente {node.section_id}")
            if node.id in graph.nodes:
                raise GraphError(f"nó duplicado: {node.id}")
            graph.nodes[node.id] = node
        for edge in edges:
            graph._add_edge(edge)
        graph._index()
        graph._check_acyclic()
        return graph

    # --- construção -------------------------------------------------------

    def _add_edge(self, edge: Edge) -> None:
        for end in (edge.prerequisite, edge.dependent):
            if end not in self.nodes:
                raise GraphError(f"vínculo usa nó inexistente: {end}")
        if edge.prerequisite == edge.dependent:
            raise GraphError(f"nó não pode ser pré-requisito de si mesmo: {edge.dependent}")
        if self.discipline_of(edge.prerequisite) != self.discipline_of(edge.dependent):
            raise GraphError(
                f"vínculo entre disciplinas não permitido: {edge.prerequisite} -> {edge.dependent}"
            )
        if edge in self.edges:
            raise GraphError(f"vínculo duplicado: {edge.prerequisite} -> {edge.dependent}")
        self.edges.append(edge)

    def _index(self) -> None:
        self._prereqs: dict[str, list[str]] = defaultdict(list)
        self._dependents: dict[str, list[str]] = defaultdict(list)
        for e in self.edges:
            self._prereqs[e.dependent].append(e.prerequisite)
            self._dependents[e.prerequisite].append(e.dependent)

    def _check_acyclic(self) -> None:
        order = self._topological(self.nodes)
        if len(order) != len(self.nodes):
            raise GraphError("os pré-requisitos formam um ciclo")
        self._topo_index = {n: i for i, n in enumerate(order)}

    def _topological(self, node_ids: Iterable[str]) -> list[str]:
        ids = set(node_ids)
        indegree = {n: sum(1 for p in self._prereqs.get(n, []) if p in ids) for n in ids}
        # Fila estável: ordem de declaração (capítulo, seção, nó)
        ready = deque(sorted((n for n, d in indegree.items() if d == 0), key=self._display_key))
        out: list[str] = []
        while ready:
            n = ready.popleft()
            out.append(n)
            for d in sorted(self._dependents.get(n, []), key=self._display_key):
                if d in ids:
                    indegree[d] -= 1
                    if indegree[d] == 0:
                        ready.append(d)
        return out

    def _display_key(self, node_id: str) -> tuple:
        node = self.nodes[node_id]
        section = self.sections[node.section_id]
        chapter = self.chapters[section.chapter_id]
        return (chapter.order, section.order, node.order, node.grade, node.id)

    # --- consultas --------------------------------------------------------

    def chapter_of(self, node_id: str) -> Chapter:
        return self.chapters[self.sections[self.nodes[node_id].section_id].chapter_id]

    def discipline_of(self, node_id: str) -> str:
        return self.chapter_of(node_id).discipline

    def prerequisites(self, node_id: str) -> list[str]:
        return list(self._prereqs.get(node_id, []))

    def dependents(self, node_id: str) -> list[str]:
        return list(self._dependents.get(node_id, []))

    def ancestors(self, node_id: str) -> set[str]:
        """Todos os pré-requisitos transitivos."""
        return self._walk(node_id, self._prereqs)

    def descendants(self, node_id: str) -> set[str]:
        return self._walk(node_id, self._dependents)

    @staticmethod
    def _walk(start: str, adjacency: dict[str, list[str]]) -> set[str]:
        seen: set[str] = set()
        stack = list(adjacency.get(start, []))
        while stack:
            n = stack.pop()
            if n not in seen:
                seen.add(n)
                stack.extend(adjacency.get(n, []))
        return seen

    def is_cross_chapter(self, edge: Edge) -> bool:
        return self.chapter_of(edge.prerequisite).id != self.chapter_of(edge.dependent).id

    def disciplines(self) -> list[str]:
        return sorted({c.discipline for c in self.chapters.values()})

    def nodes_in(self, discipline: str) -> list[str]:
        """Nós da disciplina em ordem topológica (pré-requisitos antes)."""
        return [n for n in self.topological_order() if self.discipline_of(n) == discipline]

    def topological_order(self) -> list[str]:
        return sorted(self.nodes, key=lambda n: self._topo_index[n])

    def topo_index(self, node_id: str) -> int:
        return self._topo_index[node_id]

    def chapters_in(self, discipline: str) -> list[Chapter]:
        return sorted(
            (c for c in self.chapters.values() if c.discipline == discipline), key=lambda c: c.order
        )

    def nodes_in_chapter(self, chapter_id: str) -> list[str]:
        return [n for n in self.nodes if self.chapter_of(n).id == chapter_id]

    def tree(self, discipline: str) -> list[dict]:
        """Árvore aninhada para exibição: capítulos > seções > nós."""
        out = []
        for ch in self.chapters_in(discipline):
            secs = sorted(
                (s for s in self.sections.values() if s.chapter_id == ch.id), key=lambda s: s.order
            )
            out.append(
                {
                    "id": ch.id,
                    "title": ch.title,
                    "sections": [
                        {
                            "id": s.id,
                            "title": s.title,
                            "nodes": [
                                n.id
                                for n in sorted(
                                    (n for n in self.nodes.values() if n.section_id == s.id),
                                    key=lambda n: (n.order, n.grade, n.id),
                                )
                            ],
                        }
                        for s in secs
                    ],
                }
            )
        return out
