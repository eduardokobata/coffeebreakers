"""Verificação por código dos rascunhos de questões gerados por LLM."""

from app.domain.question_check import check_draft, normalize_stem
from app.llm.base import QuestionDraft


def draft(**kw) -> QuestionDraft:
    base = dict(stem="Quanto é 1/4 + 2/4?", kind="numerica", options=None, answer="3/4",
                solution="Somamos os numeradores: 1/4 + 2/4 = 3/4. Resposta: 3/4", difficulty=2)
    base.update(kw)
    return QuestionDraft(**base)


def mc(**kw) -> QuestionDraft:
    base = dict(stem="Qual fração é maior que 1/2?", kind="multipla_escolha", options=("1/3", "2/3", "1/4"),
                answer="2/3", solution="2/3 tem mais da metade do inteiro. Resposta: 2/3", difficulty=3)
    base.update(kw)
    return QuestionDraft(**base)


def test_valid_numeric_and_multiple_choice_pass():
    assert check_draft(draft()).ok
    assert check_draft(mc()).ok


def test_direct_computation_is_redone_by_code():
    res = check_draft(draft(answer="2/4", solution="Resposta: 2/4"))
    assert not res.ok
    assert any("o código calculou 3/4" in p for p in res.problems)
    assert check_draft(draft(stem="Calcule: 120 ÷ 4", answer="30", solution="120 ÷ 4 = 30. Resposta: 30")).ok


def test_wrong_arithmetic_in_solution_is_caught():
    res = check_draft(draft(solution="1/4 + 2/4 = 3/8, logo a resposta é 3/4. Resposta: 3/4"))
    assert "conta incorreta: 1/4 + 2/4 = 3/8" in res.problems


def test_answer_must_be_exactly_one_option_and_is_normalized():
    assert any("alternativas" in p for p in check_draft(mc(answer="3/4")).problems)
    res = check_draft(mc(answer="  2/3 "))
    assert res.ok and res.draft.answer == "2/3"


def test_option_count_and_duplicates():
    assert not check_draft(mc(options=("2/3", "1/3"))).ok
    res = check_draft(mc(options=("2/3", "2/3 ", "1/4")))
    assert "alternativas repetidas" in res.problems


def test_numeric_answer_must_be_parseable_and_without_options():
    assert any("ilegível" in p for p in check_draft(draft(stem="Qual é a metade de três quartos?",
                                                            answer="três oitavos",
                                                            solution="Resposta: três oitavos")).problems)
    assert "questão numérica não deve ter alternativas" in check_draft(draft(options=("3/4",))).problems


def test_solution_must_reach_the_answer():
    res = check_draft(mc(solution="Compare com a metade do inteiro."))
    assert "a resolução não chega ao gabarito informado" in res.problems
    # numérica: o mesmo valor em outra grafia vale (0,75 == 3/4)
    assert check_draft(draft(stem="Escreva 3/4 como número decimal.", answer="0,75",
                             solution="3 ÷ 4 = 0,75. Resposta: 0,75")).ok


def test_format_limits_and_duplicates_against_the_bank():
    assert not check_draft(draft(difficulty=7)).ok
    assert not check_draft(draft(kind="dissertativa")).ok
    assert not check_draft(draft(stem="Some?")).ok
    seen = {normalize_stem("QUANTO é 1/4 + 2/4 ?")}
    assert "questão repetida (já existe no banco)" in check_draft(draft(), seen).problems
