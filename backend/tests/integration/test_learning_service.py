import pytest

from app.models import Question
from app.services import learning


def test_multi_skill_answer_updates_each_node_by_weight(api, db_session):
    q = db_session.get(Question, "EF07MA18-q4")  # EF07MA18 peso 2, EF06MA10 peso 1
    out = learning.record_answer(db_session, "aluno-bia", q, True, "estudo")
    gain_main = out.mastery_after["EF07MA18"] - out.mastery_before["EF07MA18"]
    gain_other = out.mastery_after["EF06MA10"] - out.mastery_before["EF06MA10"]
    # p_init diferentes não importam aqui: os dois nós usam os mesmos parâmetros padrão
    assert gain_main == pytest.approx(2 * gain_other, rel=1e-6)
    assert out.event.nodes == [["EF07MA18", 2], ["EF06MA10", 1]]


def test_new_student_has_roots_unlocked_and_rest_locked(api, db_session):
    evs = learning.evaluations(db_session, "aluno-bia")
    assert evs["EF06MA01"].state.value == "em_andamento"
    assert evs["EF06MA27"].state.value == "em_andamento"
    assert evs["EF07MA18"].state.value == "bloqueado"


def test_repeated_success_completes_and_unlocks_dependents(api, db_session):
    q = db_session.get(Question, "EF06MA01-q3")
    for _ in range(8):
        learning.record_answer(db_session, "aluno-bia", q, True, "estudo")
    evs = learning.evaluations(db_session, "aluno-bia")
    assert evs["EF06MA01"].state.value == "concluido"
    assert evs["EF06MA03"].state.value == "em_andamento"  # só dependia de EF06MA01
    assert evs["EF06MA07"].state.value == "bloqueado"  # ainda depende de EF06MA05
    # errar muito depois volta a enfraquecer o nó (mas os dependentes só bloqueiam abaixo de 50%)
    for _ in range(3):
        learning.record_answer(db_session, "aluno-bia", q, False, "estudo")
    evs = learning.evaluations(db_session, "aluno-bia")
    m = learning.masteries(db_session, "aluno-bia")["EF06MA01"]
    expected = "concluido_enfraquecendo" if m >= 0.5 else "em_remediacao"
    assert evs["EF06MA01"].state.value == expected
    assert (evs["EF06MA03"].state.value == "bloqueado") == (m < 0.5)
