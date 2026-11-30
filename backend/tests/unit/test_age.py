from datetime import date

import pytest

from app.domain.age import BirthDateError, age_on, check_birth_date, parse_birth_date
from app.seed.accounts import demo_birth_date

TODAY = date(2026, 11, 30)


def test_age_counts_the_birthday_itself():
    assert age_on(date(2008, 11, 30), TODAY) == 18
    assert age_on(date(2008, 12, 1), TODAY) == 17
    assert age_on(date(2008, 2, 29), date(2026, 2, 28)) == 17


@pytest.mark.parametrize("role", ["responsavel", "professor", "admin_escola"])
def test_adult_roles_need_18(role):
    assert check_birth_date(date(2008, 11, 30), role, TODAY)
    with pytest.raises(BirthDateError) as exc:
        check_birth_date(date(2008, 12, 1), role, TODAY)
    assert exc.value.code == "menor_de_idade"


def test_student_can_be_a_minor_but_the_date_must_make_sense():
    assert check_birth_date(date(2015, 5, 1), "aluno", TODAY)
    for bad in (date(2026, 12, 1), date(2025, 1, 1), date(1900, 1, 1)):
        with pytest.raises(BirthDateError):
            check_birth_date(bad, "aluno", TODAY)


@pytest.mark.parametrize("value", [None, "", "  ", "30/11/2010", "2010-13-01"])
def test_parse_rejects_missing_or_malformed(value):
    with pytest.raises(BirthDateError):
        parse_birth_date(value)


def test_demo_birth_dates_follow_the_rules():
    for uid, role, grade in [("prof-ana", "professor", None), ("resp-maria", "responsavel", None),
                             ("aluno-lucas", "aluno", 7), ("aluno-bia", "aluno", 6)]:
        birth = demo_birth_date(uid, role, grade, TODAY)
        assert check_birth_date(birth, role, TODAY) == birth
        assert demo_birth_date(uid, role, grade, TODAY) == birth  # estável
    assert 11 <= age_on(demo_birth_date("aluno-lucas", "aluno", 7, TODAY), TODAY) <= 13
