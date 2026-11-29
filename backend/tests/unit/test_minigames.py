import json
import random

import pytest

from app.domain.minigames import GAMES, IMPLEMENTATIONS, level_for_mastery
from app.domain.minigames.mixed_games import word_feedback

CASES = [(g, level, seed) for g in GAMES for level in (1, 2, 3) for seed in range(8)]


def perfect_submission(g, params, public):
    t = g.template_id
    if t == "reta_numerica":
        from app.domain.minigames.math_games import parse_label

        return {"positions": {it["id"]: float(parse_label(it["value"])) for it in params["items"]}}
    if t == "pares_memoria":
        return {"matched": sorted({c["pair"] for c in public["cards"]}), "flips": 2 * len(params["pairs"])}
    if t == "balanca":
        return {"attempts": [params["x"]]}
    if t == "chuva_respostas":
        return {"tapped": [it["id"] for it in params["items"] if it["correct"]]}
    if t == "palavra_secreta":
        return {"guesses": [params["word"]]}
    raise AssertionError(t)


@pytest.mark.parametrize("g,level,seed", CASES, ids=lambda x: getattr(x, "mode", str(x)))
def test_generated_variants_pass_autoverification_and_score(g, level, seed):
    impl = g.impl
    params = impl.generate(g.mode, level, random.Random(seed))
    assert impl.validate(params) == [], params
    public = impl.public(params, random.Random(seed))
    assert impl.score(params, public, perfect_submission(g, params, public)).score == pytest.approx(1.0)
    assert impl.score(params, public, {}).score <= 0.0 + 1e-9


@pytest.mark.parametrize("g", GAMES, ids=lambda g: f"{g.template_id}-{g.mode}")
def test_public_payload_never_leaks_the_answer(g):
    params = g.impl.generate(g.mode, 2, random.Random(1))
    public = json.dumps(g.impl.public(params, random.Random(1)), ensure_ascii=False)
    for secret_key in ('"correct"', '"value"', '"word"', '"x"'):
        assert secret_key not in public
    if g.template_id == "palavra_secreta":
        assert params["word"] not in public


def test_generation_is_deterministic_by_seed():
    g = GAMES[0]
    assert g.impl.generate(g.mode, 2, random.Random(7)) == g.impl.generate(g.mode, 2, random.Random(7))


def test_autoverification_rejects_tampered_variants():
    impls = IMPLEMENTATIONS
    bal = impls[("balanca", "equacao")]
    p = bal.generate("equacao", 2, random.Random(3))
    assert bal.validate({**p, "c": p["c"] + 1})

    reta = impls[("reta_numerica", "fracoes")]
    p = reta.generate("fracoes", 1, random.Random(3))
    p["items"][0] = {**p["items"][0], "label": "9/10"}
    assert any("não vale" in x for x in reta.validate(p))

    pares = impls[("pares_memoria", "fracao_decimal")]
    p = pares.generate("fracao_decimal", 1, random.Random(3))
    p["pairs"][0] = {**p["pairs"][0], "b": "0,123"}
    assert pares.validate(p)

    chuva = impls[("chuva_respostas", "multiplos")]
    p = chuva.generate("multiplos", 1, random.Random(3))
    p["items"][0] = {**p["items"][0], "correct": not p["items"][0]["correct"]}
    assert any("gabarito" in x for x in chuva.validate(p))

    figuras = impls[("pares_memoria", "figuras")]
    p = figuras.generate("figuras", 1, random.Random(3))
    p["pairs"][1] = {**p["pairs"][1], "b": p["pairs"][0]["b"]}
    assert any("ambígua" in x for x in figuras.validate(p))

    palavra = impls[("palavra_secreta", "ortografia")]
    assert palavra.validate({"word": "inventada", "hint": "", "max_attempts": 6})


def test_number_line_tolerance():
    reta = IMPLEMENTATIONS[("reta_numerica", "inteiros")]
    p = {"mode": "inteiros", "min": "-10", "max": "10", "tolerance": 0.04,
         "items": [{"id": "a", "value": "3", "label": "3"}, {"id": "b", "value": "-5", "label": "−5"},
                   {"id": "c", "value": "8", "label": "8"}]}
    assert reta.validate(p) == []
    res = reta.score(p, {}, {"positions": {"a": 3.7, "b": -5.9, "c": 8}})  # tolerância = 0,8
    assert [i["correct"] for i in res.items] == [True, False, True]


def test_rain_penalizes_wrong_taps():
    chuva = IMPLEMENTATIONS[("chuva_respostas", "verbos")]
    p = chuva.generate("verbos", 1, random.Random(5))
    right = [i["id"] for i in p["items"] if i["correct"]]
    wrong = [i["id"] for i in p["items"] if not i["correct"]]
    all_taps = chuva.score(p, {}, {"tapped": right + wrong}).score
    assert all_taps < 1.0
    assert chuva.score(p, {}, {"tapped": right}).score == 1.0


def test_balance_score_decreases_with_attempts():
    bal = IMPLEMENTATIONS[("balanca", "equacao")]
    p = {"mode": "equacao", "a": 2, "b": 3, "c": 11, "x": 4, "max_attempts": 5}
    assert bal.score(p, {}, {"attempts": [4]}).score == 1.0
    assert bal.score(p, {}, {"attempts": [2, 3, 4]}).score == pytest.approx(0.7)
    assert bal.score(p, {}, {"attempts": [1, 2]}).score == 0.0


@pytest.mark.parametrize(
    "secret,guess,expected",
    [
        ("jeito", "jeito", ["certo"] * 5),
        ("mexer", "meter", ["certo", "certo", "ausente", "certo", "certo"]),
        ("chuchu", "cuchuh", ["certo", "presente", "presente", "presente", "presente", "presente"]),
        ("exceção", "exceçao", ["certo"] * 5 + ["ausente", "certo"]),  # acento conta
        ("beleza", "eeeeee", ["ausente", "certo", "ausente", "certo", "ausente", "ausente"]),
    ],
)
def test_word_feedback(secret, guess, expected):
    assert word_feedback(secret, guess) == expected


def test_secret_word_guess_validation():
    palavra = IMPLEMENTATIONS[("palavra_secreta", "ortografia")]
    p = {"mode": "ortografia", "word": "jeito", "hint": "", "max_attempts": 6}
    with pytest.raises(ValueError):
        palavra.check_guess(p, "abc")
    assert palavra.score(p, {}, {"guesses": ["meter", "jeito"]}).score == pytest.approx(0.9)


def test_level_follows_mastery():
    assert [level_for_mastery(m) for m in (0.1, 0.5, 0.9)] == [1, 2, 3]
