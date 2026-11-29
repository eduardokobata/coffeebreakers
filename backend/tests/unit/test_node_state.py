import pytest

from app.domain.node_state import NodeProgress, NodeState, evaluate, evaluate_all


def state(progress, prereqs=()):
    return evaluate(progress, prereqs).state


def test_root_node_starts_in_progress():
    assert state(NodeProgress(0.2)) == NodeState.EM_ANDAMENTO


def test_locked_until_all_prereqs_reach_80():
    assert state(NodeProgress(0.2), [0.85, 0.79]) == NodeState.BLOQUEADO
    ev = evaluate(NodeProgress(0.2), [0.85, 0.80])
    assert ev.state == NodeState.EM_ANDAMENTO
    assert ev.unlocked is True


def test_unlocked_node_only_relocks_below_50():
    unlocked = NodeProgress(0.3, unlocked=True)
    assert state(unlocked, [0.65]) == NodeState.EM_ANDAMENTO  # pré-req enfraquecendo não bloqueia
    assert state(unlocked, [0.50]) == NodeState.EM_ANDAMENTO
    assert state(unlocked, [0.49]) == NodeState.BLOQUEADO
    # se o pré-requisito se recupera, volta sem precisar de 80% de novo
    assert evaluate(unlocked, [0.49]).unlocked is True
    assert state(unlocked, [0.55]) == NodeState.EM_ANDAMENTO


@pytest.mark.parametrize("m", [0.8, 0.95])
def test_completed_at_80(m):
    ev = evaluate(NodeProgress(m, unlocked=True), [])
    assert ev.state == NodeState.CONCLUIDO
    assert ev.ever_completed


@pytest.mark.parametrize("m", [0.5, 0.65, 0.79])
def test_weakening_after_completed(m):
    assert state(NodeProgress(m, ever_completed=True, unlocked=True)) == NodeState.CONCLUIDO_ENFRAQUECENDO


def test_remediation_below_50_after_completed():
    assert state(NodeProgress(0.45, ever_completed=True, unlocked=True)) == NodeState.EM_REMEDIACAO


def test_remediation_below_50_needs_evidence():
    assert state(NodeProgress(0.3, attempts=2)) == NodeState.EM_ANDAMENTO
    assert state(NodeProgress(0.3, attempts=3)) == NodeState.EM_REMEDIACAO


def test_middle_mastery_never_completed_is_in_progress():
    assert state(NodeProgress(0.7, attempts=10)) == NodeState.EM_ANDAMENTO


def test_placement_provisional_completion_kept_only_while_above_80():
    assert evaluate(NodeProgress(0.85, provisional=True), []).provisional is True
    assert evaluate(NodeProgress(0.7, provisional=True, ever_completed=True), []).provisional is False


def test_evaluate_all_on_cross_chapter_graph(doc_graph):
    progress = {
        "EF06MA01": NodeProgress(0.9),
        "EF06MA07": NodeProgress(0.9),
        "EF06MA10": NodeProgress(0.6, attempts=4),
        "EF07MA13": NodeProgress(0.85),
    }
    ev = evaluate_all(doc_graph, progress)
    assert ev["EF06MA01"].state == NodeState.CONCLUIDO
    assert ev["EF07MA13"].state == NodeState.CONCLUIDO
    assert ev["EF06MA10"].state == NodeState.EM_ANDAMENTO
    # equações precisam de variável (mesmo capítulo) E de somar frações (outro capítulo)
    assert ev["EF07MA18"].state == NodeState.BLOQUEADO
    progress["EF06MA10"] = NodeProgress(0.82, attempts=6)
    assert evaluate_all(doc_graph, progress)["EF07MA18"].state == NodeState.EM_ANDAMENTO
