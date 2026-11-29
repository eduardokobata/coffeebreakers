import pytest

from app.domain.weights import SkillTag, WeightError, investigation_order, normalize, primary_skill


def test_two_and_one_normalize_to_thirds():
    shares = normalize([SkillTag("A", 2), SkillTag("B", 1)])
    assert shares["A"] == pytest.approx(2 / 3)
    assert shares["B"] == pytest.approx(1 / 3)


def test_single_skill_gets_full_update():
    assert normalize([SkillTag("A", 1)]) == {"A": 1.0}
    assert normalize([SkillTag("A", 2)]) == {"A": 1.0}


def test_equal_weights_split_evenly():
    shares = normalize([SkillTag("A", 2), SkillTag("B", 2), SkillTag("C", 2)])
    assert all(v == pytest.approx(1 / 3) for v in shares.values())
    assert sum(shares.values()) == pytest.approx(1.0)


@pytest.mark.parametrize("weight", [0, 3, -1, 1.5])
def test_only_weights_one_or_two(weight):
    with pytest.raises(WeightError):
        normalize([SkillTag("A", weight)])


def test_rejects_empty_and_duplicates():
    with pytest.raises(WeightError):
        normalize([])
    with pytest.raises(WeightError):
        normalize([SkillTag("A", 1), SkillTag("A", 2)])


def test_error_investigates_heaviest_skill_first():
    tags = [SkillTag("B", 1), SkillTag("A", 2), SkillTag("C", 1)]
    assert primary_skill(tags) == "A"
    # empate mantém a ordem declarada
    assert investigation_order(tags) == ["A", "B", "C"]
