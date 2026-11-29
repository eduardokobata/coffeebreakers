import pytest

from app.domain.bkt import (
    GAME_RESULT_FACTOR,
    LOW_CONFIDENCE_OBSERVATIONS,
    BKTParams,
    Confidence,
    EvidenceSource,
    MasteryEstimate,
    apply_answer,
    bkt_step,
    posterior,
    update_estimate,
    weighted_update,
)
from app.domain.weights import SkillTag

P = BKTParams(p_init=0.3, p_learn=0.1, p_slip=0.1, p_guess=0.2)


def test_posterior_matches_closed_form():
    # correto: 0.3*0.9 / (0.3*0.9 + 0.7*0.2) = 0.27/0.41
    assert posterior(0.3, True, P) == pytest.approx(0.27 / 0.41)
    # errado: 0.3*0.1 / (0.3*0.1 + 0.7*0.8) = 0.03/0.59
    assert posterior(0.3, False, P) == pytest.approx(0.03 / 0.59)


def test_step_adds_learning_transition():
    post = 0.27 / 0.41
    assert bkt_step(0.3, True, P) == pytest.approx(post + (1 - post) * 0.1)


def test_correct_raises_and_wrong_lowers():
    assert bkt_step(0.5, True, P) > 0.5
    assert posterior(0.5, False, P) < 0.5


def test_repeated_correct_answers_converge_above_approval():
    p = P.p_init
    for _ in range(6):
        p = bkt_step(p, True, P)
    assert p >= 0.8


def test_weight_interpolates_update():
    full = weighted_update(0.3, True, P, 1.0)
    two_thirds = weighted_update(0.3, True, P, 2 / 3)
    one_third = weighted_update(0.3, True, P, 1 / 3)
    assert full > two_thirds > one_third > 0.3
    assert two_thirds - 0.3 == pytest.approx((full - 0.3) * 2 / 3)
    assert weighted_update(0.3, True, P, 0.0) == pytest.approx(0.3)


def test_probability_stays_in_open_interval():
    p = 0.999999
    for _ in range(50):
        p = weighted_update(p, True, P)
    assert 0 < p < 1


@pytest.mark.parametrize(
    "kwargs", [{"p_slip": 0.5}, {"p_guess": 0.6}, {"p_init": 1.2}, {"p_learn": -0.1}]
)
def test_invalid_params(kwargs):
    with pytest.raises(ValueError):
        BKTParams(**kwargs)


def test_apply_answer_uses_normalized_weights_per_node():
    estimates = {"A": MasteryEstimate(0.3), "B": MasteryEstimate(0.3)}
    out = apply_answer(estimates, [SkillTag("A", 2), SkillTag("B", 1)], True, {"A": P, "B": P})
    gain_a = out["A"].p - 0.3
    gain_b = out["B"].p - 0.3
    assert gain_a == pytest.approx(2 * gain_b)
    assert out["A"].observations == out["B"].observations == 1


def test_apply_answer_initializes_missing_node_from_params():
    out = apply_answer({}, [SkillTag("X", 1)], False, {"X": P})
    assert out["X"].p == pytest.approx(bkt_step(P.p_init, False, P))


def test_game_result_counts_much_less_than_question():
    est = MasteryEstimate(0.4)
    q = update_estimate(est, True, P, source=EvidenceSource.QUESTAO)
    g = update_estimate(est, True, P, source=EvidenceSource.MINIJOGO_RESULTADO)
    assert g.p - 0.4 == pytest.approx((q.p - 0.4) * GAME_RESULT_FACTOR)


def test_low_confidence_estimate_corrects_faster_then_becomes_normal():
    placed = MasteryEstimate(0.85, Confidence.BAIXA, provisional=True)
    normal = MasteryEstimate(0.85)
    wrong_low = update_estimate(placed, False, P)
    wrong_normal = update_estimate(normal, False, P)
    assert wrong_low.p < wrong_normal.p  # reduz mais rápido
    right_low = update_estimate(MasteryEstimate(0.3, Confidence.BAIXA), True, P)
    assert right_low.p > update_estimate(MasteryEstimate(0.3), True, P).p  # e sobe mais rápido
    assert right_low.p <= 0.999

    est = placed
    for _ in range(LOW_CONFIDENCE_OBSERVATIONS):
        assert est.confidence == Confidence.BAIXA
        est = update_estimate(est, True, P)
    assert est.confidence == Confidence.NORMAL
    assert est.provisional is False
