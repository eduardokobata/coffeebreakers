"""Carrega o grafo-base do banco para o domínio. O grafo é fixo na PoC, então fica em cache."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import graph as g
from app.domain.bkt import BKTParams
from app.models import Chapter, PrerequisiteEdge, Question, Section, SkillNode
from app.domain.selector import coverage

DISCIPLINES = {"matematica": "Matemática", "lingua_portuguesa": "Língua Portuguesa"}


@dataclass
class LoadedGraph:
    graph: g.KnowledgeGraph
    params: dict[str, BKTParams]
    nodes: dict[str, SkillNode]


_cache: dict[int, LoadedGraph] = {}


def invalidate() -> None:
    _cache.clear()


def load(db: Session) -> LoadedGraph:
    key = id(db.get_bind())
    if key in _cache:
        return _cache[key]
    chapters = db.scalars(select(Chapter)).all()
    sections = db.scalars(select(Section)).all()
    nodes = db.scalars(select(SkillNode)).all()
    edges = db.scalars(select(PrerequisiteEdge)).all()
    graph = g.KnowledgeGraph.build(
        [g.Chapter(c.id, c.discipline, c.title, c.order) for c in chapters],
        [g.Section(s.id, s.chapter_id, s.title, s.order) for s in sections],
        [g.Node(n.id, n.section_id, n.title, n.grade, n.order, n.grade_max) for n in nodes],
        [g.Edge(e.prerequisite_id, e.dependent_id) for e in edges],
    )
    loaded = LoadedGraph(
        graph=graph,
        params={n.id: BKTParams(n.p_init, n.p_learn, n.p_slip, n.p_guess) for n in nodes},
        nodes={n.id: n for n in nodes},
    )
    _cache[key] = loaded
    return loaded


def node_dict(lg: LoadedGraph, node_id: str) -> dict:
    n = lg.nodes[node_id]
    graph = lg.graph
    return {
        "id": n.id,
        "title": n.title,
        "description": n.description,
        "grade": n.grade,
        "grade_max": n.grade_max,
        "mapping_status": n.mapping_status,
        "chapter_id": graph.chapter_of(n.id).id,
        "section_id": n.section_id,
        "prerequisites": [
            {
                "id": p,
                "title": lg.nodes[p].title,
                "cross_chapter": graph.is_cross_chapter(g.Edge(p, n.id)),
                "chapter": graph.chapter_of(p).title,
            }
            for p in graph.prerequisites(n.id)
        ],
        "dependents": graph.dependents(n.id),
    }


def tree(lg: LoadedGraph, discipline: str, db: Session) -> list[dict]:
    sections = {s.id: s for s in db.scalars(select(Section)).all()}
    out = []
    for ch in lg.graph.tree(discipline):
        out.append(
            {
                "id": ch["id"],
                "title": ch["title"],
                "sections": [
                    {
                        "id": s["id"],
                        "title": s["title"],
                        "campo": sections[s["id"]].campo,
                        "nodes": [node_dict(lg, n) for n in s["nodes"]],
                    }
                    for s in ch["sections"]
                ],
            }
        )
    return out


def coverage_report(db: Session) -> dict[str, dict]:
    diffs: dict[str, list[int]] = {n: [] for n in db.scalars(select(SkillNode.id)).all()}
    for question in db.scalars(select(Question).where(Question.status == "aprovado")).all():
        for skill in question.skills:
            diffs.setdefault(skill.node_id, []).append(question.difficulty)
    return {
        node_id: {"levels": list(status.levels), "launchable": status.launchable, "questions": len(diffs[node_id])}
        for node_id, status in coverage(diffs).items()
    }
