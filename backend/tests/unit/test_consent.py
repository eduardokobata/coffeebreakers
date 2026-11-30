from datetime import datetime

import pytest

from app.domain.consent import (
    MAX_CLASS_SIZE,
    ConsentRecord,
    ConsentRequired,
    EnrollmentError,
    NotGuardian,
    check_enrollment,
    has_active_consent,
    require_consent,
    require_guardian_of,
)

T0 = datetime(2026, 11, 1)
T1 = datetime(2026, 11, 10)
T2 = datetime(2026, 11, 20)


def test_no_record_means_no_processing():
    assert not has_active_consent([], "aluno", "mae")
    with pytest.raises(ConsentRequired) as exc:
        require_consent([], "aluno", "mae")
    assert exc.value.code == "consentimento_necessario"


def test_granted_then_revoked_then_granted_again():
    granted = ConsentRecord("mae", "aluno", T0)
    revoked = ConsentRecord("mae", "aluno", T0, revoked_at=T1)
    regranted = ConsentRecord("mae", "aluno", T2)
    assert has_active_consent([granted], "aluno", "mae")
    assert not has_active_consent([revoked], "aluno", "mae")
    assert has_active_consent([revoked, regranted], "aluno", "mae")


def test_only_the_childs_guardian_consent_counts():
    other = ConsentRecord("vizinho", "aluno", T0)
    assert not has_active_consent([other], "aluno", "mae")
    with pytest.raises(NotGuardian):
        require_guardian_of("professor", "mae")
    require_guardian_of("mae", "mae")


def test_enrollment_requires_consent_and_respects_cap():
    with pytest.raises(ConsentRequired):
        check_enrollment("a", consented=False, current_members=[])
    check_enrollment("a", consented=True, current_members=[f"s{i}" for i in range(MAX_CLASS_SIZE - 1)])
    assert MAX_CLASS_SIZE == 150  # sem limite de 20; 150 é o teto técnico
    with pytest.raises(EnrollmentError, match="150"):
        check_enrollment("a", consented=True, current_members=[f"s{i}" for i in range(MAX_CLASS_SIZE)])
    with pytest.raises(EnrollmentError):
        check_enrollment("a", consented=True, current_members=["a"])
