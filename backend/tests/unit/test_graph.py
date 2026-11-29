import pytest

from app.domain.graph import Chapter, Edge, GraphError, KnowledgeGraph, Node, Section
from tests.conftest import LP, MA


def test_cross_chapter_prerequisites_are_allowed(doc_graph):
    assert set(doc_graph.prerequisites("EF07MA18")) == {"EF07MA13", "EF06MA10"}
    cross = [e for e in doc_graph.edges if doc_graph.is_cross_chapter(e)]
    assert Edge("EF06MA10", "EF07MA18") in cross
    assert Edge("EF06MA01", "EF07MA13") in cross
    assert Edge("EF07MA13", "EF07MA18") not in cross


def test_transitive_walks(doc_graph):
    assert doc_graph.ancestors("EF07MA18") == {"EF07MA13", "EF06MA10", "EF06MA07", "EF06MA01"}
    assert doc_graph.descendants("EF06MA01") == {"EF06MA07", "EF06MA10", "EF07MA13", "EF07MA18"}


def test_topological_order_puts_prereqs_first(doc_graph):
    order = doc_graph.topological_order()
    for e in doc_graph.edges:
        assert order.index(e.prerequisite) < order.index(e.dependent)


def test_nodes_in_discipline_are_separate(doc_graph):
    assert set(doc_graph.nodes_in(LP)) == {"EF67LP01", "EF69LP03"}
    assert "EF67LP01" not in doc_graph.nodes_in(MA)


def test_tree_is_nested_chapter_section_node(doc_graph):
    tree = doc_graph.tree(MA)
    assert [c["title"] for c in tree] == ["Números", "Álgebra"]
    fra = tree[0]["sections"][1]
    assert fra["title"] == "Frações"
    assert fra["nodes"] == ["EF06MA07", "EF06MA10"]


def _base():
    chapters = [Chapter("M", MA, "Números"), Chapter("L", LP, "Leitura")]
    sections = [Section("MS", "M", "s"), Section("LS", "L", "s")]
    nodes = [Node("A", "MS", "a", 6), Node("B", "MS", "b", 6), Node("X", "LS", "x", 6)]
    return chapters, sections, nodes


def test_rejects_cross_discipline_edge():
    with pytest.raises(GraphError, match="entre disciplinas"):
        KnowledgeGraph.build(*_base(), [Edge("A", "X")])


def test_rejects_cycles_self_loops_and_unknown_nodes():
    with pytest.raises(GraphError, match="ciclo"):
        KnowledgeGraph.build(*_base(), [Edge("A", "B"), Edge("B", "A")])
    with pytest.raises(GraphError):
        KnowledgeGraph.build(*_base(), [Edge("A", "A")])
    with pytest.raises(GraphError):
        KnowledgeGraph.build(*_base(), [Edge("A", "Z")])


def test_rejects_dangling_hierarchy():
    chapters, sections, nodes = _base()
    with pytest.raises(GraphError):
        KnowledgeGraph.build(chapters, sections, [*nodes, Node("Q", "NOPE", "q", 6)], [])
