import pytest

from app.domain.answers import is_correct, parse_numeric


@pytest.mark.parametrize(
    "expected,given",
    [("30", "30,00"), ("17,5", "17.5"), ("-9", "−9"), ("3/4", "0,75"), ("12", " 12 "), ("1000", "1000")],
)
def test_numeric_answers_are_compared_by_value(expected, given):
    assert is_correct("numerica", expected, given)


@pytest.mark.parametrize("given", ["31", "abc", "", "3/0", "1.000.000"])
def test_wrong_or_invalid_numeric(given):
    assert not is_correct("numerica", "30", given)


def test_multiple_choice_ignores_case_and_spaces():
    assert is_correct("multipla_escolha", "Para o ponto de ônibus", "  para o ponto  de ônibus")
    assert not is_correct("multipla_escolha", "1/2", "2/4")


def test_parse_numeric():
    assert parse_numeric("2,5") == parse_numeric("5/2")
    assert parse_numeric("x") is None
