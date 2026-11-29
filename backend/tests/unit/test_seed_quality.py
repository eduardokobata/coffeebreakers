"""O seed é conteúdo curado: estas checagens fazem o papel da revisão automática."""

from collections import defaultdict

import pytest

from app.domain.answers import is_correct
from app.domain.graph import Edge
from app.domain.grounding import check_arithmetic, verify_generated
from app.domain.selector import MIN_DIFFICULTY_LEVELS
from app.domain.weights import SkillTag, validate_tags
from app.seed.loader import SEEDS, validate_graph

NODES = {n.id: n for s in SEEDS for n in s.nodes}
QUESTIONS = [q for s in SEEDS for q in s.questions]


def test_graph_is_valid_and_has_cross_chapter_links_in_both_disciplines():
    graph = validate_graph()
    assert len(graph.nodes) == len(NODES)
    for discipline in ("matematica", "lingua_portuguesa"):
        cross = [
            (a, b) for s in SEEDS for a, b in s.edges
            if graph.discipline_of(a) == discipline and graph.is_cross_chapter(Edge(a, b))
        ]
        assert len(cross) >= 3, discipline


def test_doc_example_is_present():
    graph = validate_graph()
    assert {"EF07MA13", "EF06MA10"} <= set(graph.prerequisites("EF07MA18"))


def test_every_node_has_questions_in_at_least_three_levels():
    levels = defaultdict(set)
    for q in QUESTIONS:
        for node, _ in q.skills:
            levels[node].add(q.difficulty)
    for node_id in NODES:
        assert len(levels[node_id]) >= MIN_DIFFICULTY_LEVELS, node_id


def test_questions_are_well_formed():
    ids = [q.id for q in QUESTIONS]
    assert len(ids) == len(set(ids))
    for q in QUESTIONS:
        validate_tags([SkillTag(n, w) for n, w in q.skills])
        assert all(n in NODES for n, _ in q.skills), q.id
        assert 1 <= q.difficulty <= 5
        if q.options:
            assert q.answer in q.options, q.id
            assert len(set(q.options)) == len(q.options), q.id
        else:
            assert is_correct("numerica", q.answer, q.answer), q.id
    assert sum(1 for q in QUESTIONS if len(q.skills) > 1) >= 15  # várias questões multi-habilidade


@pytest.mark.parametrize("node", list(NODES.values()), ids=lambda n: n.id)
def test_approved_explanations_pass_grounding(node):
    result = verify_generated(node.explanation, set(node.terms))
    assert result.ok, (node.id, result.problems)
    if node.example:  # exemplo resolvido é curto: só as contas precisam bater
        assert check_arithmetic(node.example) == [], node.id


def test_extra_variants_pass_grounding():
    for seed in SEEDS:
        for item in seed.extra_content:
            result = verify_generated(item.body, set(NODES[item.node_id].terms))
            assert result.ok, (item.node_id, item.variant, result.problems)
