from fractions import Fraction

from app.domain.grounding import check_anchoring, check_arithmetic, parse_number, verify_generated


def test_parse_numbers():
    assert parse_number("3/4") == Fraction(3, 4)
    assert parse_number("0,25") == Fraction(1, 4)
    assert parse_number("12") == 12


def test_correct_arithmetic_passes():
    text = "Veja: 1/2 + 1/4 = 3/4 e também 0,5 + 0,25 = 0,75. Por fim 6 × 7 = 42 e 10 ÷ 4 = 5/2."
    assert check_arithmetic(text) == []


def test_wrong_arithmetic_is_caught():
    problems = check_arithmetic("Somando, 1/2 + 1/3 = 2/5.")
    assert problems and "2/5" in problems[0]
    assert check_arithmetic("Logo 7 - 10 = 3.")


def test_division_by_zero_is_flagged():
    assert check_arithmetic("5 ÷ 0 = 0")


def test_anchoring_requires_corpus_terms():
    terms = {"numerador", "denominador", "fração"}
    assert check_anchoring("Na fração, o numerador fica em cima.", terms) == []
    assert check_anchoring("Um texto qualquer sobre futebol.", terms)
    assert check_anchoring("qualquer", set())


def test_verify_generated_combines_checks():
    terms = {"numerador", "denominador"}
    good = verify_generated("Some os numeradores quando o denominador é igual: 1/5 + 2/5 = 3/5.", terms)
    assert good.ok
    bad = verify_generated("Some os numeradores quando o denominador é igual: 1/5 + 2/5 = 3/10.", terms)
    assert not bad.ok


def test_colon_as_punctuation_is_not_division():
    assert check_arithmetic("Com denominador 24: 3/8 = 9/24 e 1/3 = 8/24.") == []
    assert check_arithmetic("8 : 2 = 4") == []
    assert check_arithmetic("8 : 2 = 5")
