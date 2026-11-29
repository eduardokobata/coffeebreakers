import pytest

from app.domain.diagnosis import (
    Diagnosis,
    DiagnosisConfig,
    ReviewStep,
    diagnosis_target,
    run_diagnosis,
    should_trigger,
)
from app.domain.weights import SkillTag

TARGET = "EF07MA18"


def low_everywhere(graph, value=0.6):
    return {n: value for n in graph.nodes}


def test_trigger_rules():
    assert should_trigger(False, 0.9)
    assert should_trigger(True, 0.45)
    assert not should_trigger(True, 0.6)


def test_target_is_heaviest_skill_on_error():
    tags = [SkillTag("EF06MA10", 1), SkillTag("EF07MA18", 2)]
    assert diagnosis_target(tags, False, {}) == "EF07MA18"
    assert diagnosis_target(tags, True, {"EF06MA10": 0.4, "EF07MA18": 0.9}) == "EF06MA10"
    assert diagnosis_target(tags, True, {"EF06MA10": 0.7, "EF07MA18": 0.9}) is None


def test_tests_direct_prereqs_first_then_descends_only_where_failing(doc_graph):
    # A lacuna real está em comparar frações (EF06MA07), dois níveis abaixo e em outro capítulo.
    failing = {"EF06MA10", "EF06MA07"}
    result = run_diagnosis(doc_graph, TARGET, low_everywhere(doc_graph), lambda n: n not in failing)
    probed = [n for n, _ in result.probes]
    # nível 1: os dois pré-requisitos diretos (um de cada capítulo)
    assert set(probed[:2]) == {"EF07MA13", "EF06MA10"}
    # desce só por EF06MA10, que falhou; variável/incógnita passou, então não desce por ela
    assert probed[2] == "EF06MA07"
    assert "EF06MA01" in probed  # pré-requisito de EF06MA07, que falhou
    assert result.gaps == ["EF06MA10", "EF06MA07"]
    assert result.gap_edges == [("EF06MA10", TARGET), ("EF06MA07", "EF06MA10")]


def test_review_section_climbs_back_to_original_node(doc_graph):
    failing = {"EF06MA10", "EF06MA07"}
    result = run_diagnosis(doc_graph, TARGET, low_everywhere(doc_graph), lambda n: n not in failing)
    assert result.review == [
        ReviewStep("EF06MA07", "revisao"),
        ReviewStep("EF06MA10", "revisao"),
        ReviewStep(TARGET, "retorno"),
    ]


def test_skips_prereqs_with_high_mastery(doc_graph):
    masteries = low_everywhere(doc_graph)
    masteries["EF07MA13"] = 0.92
    result = run_diagnosis(doc_graph, TARGET, masteries, lambda n: False)
    assert "EF07MA13" in result.skipped
    assert "EF07MA13" not in [n for n, _ in result.probes]


def test_question_cap(doc_graph):
    cfg = DiagnosisConfig(max_questions=2)
    result = run_diagnosis(doc_graph, TARGET, low_everywhere(doc_graph), lambda n: False, cfg)
    assert len(result.probes) == 2


def test_depth_cap(doc_graph):
    cfg = DiagnosisConfig(max_depth=1)
    result = run_diagnosis(doc_graph, TARGET, low_everywhere(doc_graph), lambda n: False, cfg)
    assert {n for n, _ in result.probes} == {"EF07MA13", "EF06MA10"}


def test_low_mastery_after_correct_answer_still_counts_as_gap(doc_graph):
    diag = Diagnosis(doc_graph, "EF06MA10", low_everywhere(doc_graph))
    node = diag.next_probe()
    assert node == "EF06MA07"
    diag.record(node, True, mastery_after=0.42)
    assert diag.gaps == ["EF06MA07"]


def test_personal_edge_weights_change_probe_order(doc_graph):
    masteries = low_everywhere(doc_graph)
    diag = Diagnosis(doc_graph, TARGET, masteries, edge_weights={("EF06MA10", TARGET): 3.0})
    assert diag.next_probe() == "EF06MA10"
    diag2 = Diagnosis(doc_graph, TARGET, masteries, edge_weights={("EF07MA13", TARGET): 3.0})
    assert diag2.next_probe() == "EF07MA13"


def test_no_gaps_still_reviews_original_node(doc_graph):
    result = run_diagnosis(doc_graph, TARGET, low_everywhere(doc_graph), lambda n: True)
    assert result.gaps == []
    assert result.review == [ReviewStep(TARGET, "retorno")]


def test_record_requires_pending_probe(doc_graph):
    diag = Diagnosis(doc_graph, TARGET, low_everywhere(doc_graph))
    with pytest.raises(ValueError):
        diag.record("EF06MA01", True)
    node = diag.next_probe()
    assert diag.next_probe() == node  # idempotente até registrar
    diag.record(node, True)
