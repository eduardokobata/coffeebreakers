import pytest

from app.domain.node_state import NodeEvaluation, NodeState
from app.domain.selector import (
    ContentCandidate,
    ExplanationVariant,
    QuestionCandidate,
    TrustLevel,
    choose_content,
    choose_question,
    coverage,
    explanation_variant,
    next_node_to_study,
    target_difficulty,
)


@pytest.mark.parametrize("m,level", [(0.0, 1), (0.25, 2), (0.5, 3), (0.7, 4), (0.85, 5), (1.0, 5)])
def test_target_difficulty_follows_mastery(m, level):
    assert target_difficulty(m) == level


def test_difficulty_calibrates_to_recent_performance():
    assert target_difficulty(0.5, [True, True, True]) == 4
    assert target_difficulty(0.5, [True, False, False]) == 2
    assert target_difficulty(0.95, [True, True, True]) == 5  # teto


def test_choose_question_prefers_unseen_then_closest_level():
    qs = [
        QuestionCandidate("q1", 3, times_seen=1),
        QuestionCandidate("q2", 5),
        QuestionCandidate("q3", 2),
    ]
    assert choose_question(qs, 3).id == "q3"
    assert choose_question([QuestionCandidate("q1", 3, 2), QuestionCandidate("q4", 3, 1)], 3).id == "q4"
    assert choose_question([], 3) is None


def test_explanation_depth():
    assert explanation_variant(0.2) == ExplanationVariant.APROFUNDADA
    assert explanation_variant(0.6) == ExplanationVariant.PADRAO
    assert explanation_variant(0.9) == ExplanationVariant.CURTA
    assert explanation_variant(0.9, NodeState.EM_REMEDIACAO) == ExplanationVariant.APROFUNDADA


def test_content_prefers_trusted_and_never_rejected():
    items = [
        ContentCandidate("gen", ExplanationVariant.CURTA, TrustLevel.GERADO_NAO_VALIDADO),
        ContentCandidate("ok", ExplanationVariant.CURTA, TrustLevel.APROVADO),
        ContentCandidate("bad", ExplanationVariant.PADRAO, TrustLevel.REJEITADO),
    ]
    assert choose_content(items, ExplanationVariant.CURTA).id == "ok"
    # sem a variante pedida, cai para a mais confiável disponível
    assert choose_content(items, ExplanationVariant.PADRAO).id == "ok"
    assert choose_content([items[2]], ExplanationVariant.PADRAO) is None


def test_coverage_rule_needs_three_levels():
    cov = coverage({"A": [1, 3, 3, 5], "B": [2, 2, 4]})
    assert cov["A"].launchable and cov["A"].levels == (1, 3, 5)
    assert not cov["B"].launchable


def _ev(state):
    return NodeEvaluation(state, True, False, False)


def test_next_node_prioritizes_remediation(doc_graph):
    evs = {
        "EF06MA01": _ev(NodeState.CONCLUIDO),
        "EF06MA07": _ev(NodeState.EM_ANDAMENTO),
        "EF07MA13": _ev(NodeState.EM_REMEDIACAO),
        "EF06MA10": _ev(NodeState.BLOQUEADO),
    }
    assert next_node_to_study(doc_graph, evs) == "EF07MA13"
    evs["EF07MA13"] = _ev(NodeState.CONCLUIDO)
    assert next_node_to_study(doc_graph, evs) == "EF06MA07"
    assert next_node_to_study(doc_graph, evs, discipline="lingua_portuguesa") is None
