from dataclasses import replace
from datetime import date, datetime, timedelta

import pytest

from app.domain.node_state import NodeProgress, evaluate_all
from app.domain.report_facts import MIN_TREND_ANSWERS, build_facts
from app.domain.report_templates import Audience, render
from app.domain.report_validator import validate

NOW = datetime(2026, 11, 29, 18, 0)


@pytest.fixture
def facts(doc_graph):
    masteries = {
        "EF06MA01": 0.92,
        "EF06MA07": 0.42,
        "EF06MA10": 0.55,
        "EF07MA13": 0.81,
        "EF07MA18": 0.30,
        "EF67LP01": 0.88,
        "EF69LP03": 0.40,
    }
    progress = {n: NodeProgress(m, attempts=4) for n, m in masteries.items()}
    evaluations = evaluate_all(doc_graph, progress)
    answers = [(NOW - timedelta(days=2, hours=i), ["EF06MA07", "EF06MA10"], i % 3 != 0) for i in range(6)]
    answers.append((NOW - timedelta(days=20), ["EF67LP01"], True))
    history = {"MA-NUM": [(date(2026, 11, 10), 0.40)]}
    return build_facts(
        student_name="Lucas Almeida",
        graph=doc_graph,
        masteries=masteries,
        evaluations=evaluations,
        answers=answers,
        gaps=[("EF06MA07", "EF07MA18")],
        chapter_history=history,
        as_of=NOW,
        xp=340,
        level=4,
    )


def test_facts_come_only_from_student_data(facts):
    by_title = {c.title: c for c in facts.chapters}
    assert by_title["Números"].mastery_pct == round((0.92 + 0.42 + 0.55) / 3 * 100)
    assert by_title["Números"].completed == 1
    assert by_title["Números"].total == 3
    assert facts.days_since_last_activity == 2
    assert facts.answers_recent == 6
    assert facts.correct_recent == 4
    assert facts.gaps[0].node_id == "EF06MA07"
    assert facts.gaps[0].origin_title == "Resolver equações do 1º grau"
    assert facts.strongest.title == "Leitura"


def test_trend_needs_minimum_data(doc_graph, facts):
    assert len(facts.trends) == 1
    trend = facts.trends[0]
    assert trend.chapter_title == "Números"
    numeros = next(c for c in facts.chapters if c.chapter_id == "MA-NUM")
    assert trend.delta_pp == numeros.mastery_pct - 40
    assert MIN_TREND_ANSWERS <= 6


def test_no_trend_without_enough_answers(doc_graph):
    f = build_facts(
        student_name="Ana",
        graph=doc_graph,
        masteries={"EF06MA01": 0.9},
        evaluations={},
        answers=[(NOW - timedelta(days=1), ["EF06MA01"], True)],
        gaps=[],
        chapter_history={"MA-NUM": [(date(2026, 11, 1), 0.1)]},
        as_of=NOW,
    )
    assert f.trends == []


@pytest.mark.parametrize("audience", list(Audience))
def test_templates_pass_factual_validation(facts, audience):
    text = render(audience, facts)
    result = validate(text, facts)
    assert result.ok, result.problems


def test_audiences_get_their_own_view(facts):
    student = render(Audience.ALUNO, facts)
    guardian = render(Audience.RESPONSAVEL, facts)
    teacher = render(Audience.PROFESSOR, facts)
    assert "EF06MA07" in teacher and "EF06MA07" not in student and "EF06MA07" not in guardian
    assert "revisão dessas bases" in guardian
    assert len(student) < len(guardian)


def test_validator_rejects_invented_numbers(facts):
    result = validate("Lucas acertou 97% das questões de Álgebra.", facts)
    assert not result.ok
    assert any("97" in p for p in result.problems)


def test_validator_rejects_invented_skills(facts):
    result = validate("Lucas precisa revisar EF09MA05.", facts)
    assert not result.ok


def test_validator_ignores_numbers_inside_known_titles(facts):
    text = "Lucas está estudando Resolver equações do 1º grau."
    assert validate(text, facts).ok


def test_validator_rejects_alarming_language(facts):
    result = validate("O desempenho de Lucas em Números é preocupante.", facts)
    assert not result.ok


def test_no_activity_report(facts):
    quiet = replace(facts, answers_recent=0, correct_recent=0, days_since_last_activity=None)
    text = render(Audience.RESPONSAVEL, quiet)
    assert "não estudou" in text
    assert validate(text, quiet).ok


def test_guardian_text_only_states_what_facts_support(facts):
    from dataclasses import replace

    from app.domain.report_facts import TrendFact

    falling = replace(facts, trends=[TrendFact("MA-NUM", "Números", -8), TrendFact("LP-LEI", "Leitura", 6)])
    text = render(Audience.RESPONSAVEL, falling)
    assert "já foi sugerida" not in text  # não promete ações que os dados não registram
    assert "caiu um pouco (8 pontos)" in text and "subiu (6 pontos)" in text
    assert validate(text, falling).ok
