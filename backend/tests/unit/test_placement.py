import pytest

from app.domain.bkt import Confidence
from app.domain.placement import Placement, PlacementConfig, estimate_from_answers
from tests.conftest import LP, MA


def test_config_enforces_30_to_40_unless_quick():
    PlacementConfig(30)
    PlacementConfig(40)
    with pytest.raises(ValueError):
        PlacementConfig(29)
    with pytest.raises(ValueError):
        PlacementConfig(41)
    assert PlacementConfig(8, quick=True).total_questions == 8


def test_starts_at_student_grade_and_alternates_disciplines(doc_graph):
    pl = Placement(doc_graph, grade=7, config=PlacementConfig(4, quick=True))
    first = pl.next_node()
    assert doc_graph.nodes[first].grade == 7
    pl.record(first, True)
    second = pl.next_node()
    assert doc_graph.discipline_of(first) != doc_graph.discipline_of(second)
    assert doc_graph.nodes[second].grade == 7


def test_wrong_answer_descends_to_prerequisites(doc_graph):
    pl = Placement(doc_graph, grade=7, config=PlacementConfig(6, quick=True), disciplines=[MA])
    first = pl.next_node()
    assert first == "EF07MA13"
    pl.record(first, False)
    assert pl.next_node() == "EF06MA01"  # pré-requisito, à frente da fila


def test_correct_answer_climbs_to_dependents(doc_graph):
    pl = Placement(doc_graph, grade=6, config=PlacementConfig(3, quick=True), disciplines=[MA])
    assert pl.next_node() == "EF06MA01"
    pl.record("EF06MA01", True)
    asked = ["EF06MA01"]
    while (n := pl.next_node()) is not None:
        asked.append(n)
        pl.record(n, True)
    assert pl.finished
    assert len(asked) == 3


def test_stops_at_budget_and_when_graph_exhausted(doc_graph):
    pl = Placement(doc_graph, grade=6, config=PlacementConfig(30))
    count = 0
    while (n := pl.next_node()) is not None:
        pl.record(n, count % 2 == 0)
        count += 1
    assert count == len(doc_graph.nodes)  # grafo pequeno acaba antes das 30


def test_record_must_match_current_question(doc_graph):
    pl = Placement(doc_graph, grade=6, config=PlacementConfig(3, quick=True))
    with pytest.raises(ValueError):
        pl.record("EF07MA18", True)


def test_estimates_are_low_confidence_and_provisional_above_80(doc_graph):
    est = estimate_from_answers(doc_graph, [("EF06MA10", True), ("EF07MA13", False)], {})
    assert est["EF06MA10"].p >= 0.8
    assert est["EF06MA10"].provisional
    assert est["EF07MA13"].p < 0.5
    assert not est["EF07MA13"].provisional
    assert all(e.confidence == Confidence.BAIXA for e in est.values())


def test_estimates_propagate_through_graph(doc_graph):
    est = estimate_from_answers(doc_graph, [("EF06MA10", True), ("EF07MA13", False)], {})
    # domina somar frações -> provavelmente domina os pré-requisitos (inclusive decimais)
    assert est["EF06MA07"].p >= 0.75
    assert est["EF06MA01"].p >= 0.75
    # não domina variável -> equações (dependente) também baixo
    assert est["EF07MA18"].p < 0.5
    assert LP not in {doc_graph.discipline_of(n) for n in est}


def test_skip_moves_on_without_consuming_the_total_or_creating_evidence(doc_graph):
    pl = Placement(doc_graph, grade=7, config=PlacementConfig(2, quick=True), disciplines=[MA])
    skipped = pl.next_node()
    pl.skip(skipped)
    following = pl.next_node()
    assert following not in (None, skipped)
    assert pl.answers == []
    pl.record(following, True)
    assert pl.next_node() not in (None, skipped)  # o total (2) ainda não foi atingido
    with pytest.raises(ValueError):
        pl.skip("EF06MA01" if pl.next_node() != "EF06MA01" else "EF07MA13")
