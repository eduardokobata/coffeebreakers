"""Portão de consentimento, hierarquia de contas e turmas (seções 2 e 10 do design)."""

from sqlalchemy import func, select

from app.models import AnswerEvent, Question, StudentNodeState
from app.models import WhatsAppContact
from app.services import learning
from app.domain.consent import ConsentRequired

import pytest


def _class(api, headers, name):
    return next(c for c in api.client.get("/api/admin/turmas", headers=headers).json() if c["name"] == name)


def test_student_without_consent_is_blocked_from_processing(api):
    headers = api.login("pedro@aluno.demo")
    me = api.client.get("/api/auth/me", headers=headers).json()
    assert me["student"]["consent"] is False
    res = api.client.get("/api/alunos/aluno-pedro/progresso", headers=headers)
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "consentimento_necessario"


def test_no_answer_is_recorded_without_consent(api, db_session):
    question = db_session.get(Question, "EF06MA01-q1")
    with pytest.raises(ConsentRequired):
        learning.record_answer(db_session, "aluno-pedro", question, True, "estudo")
    db_session.rollback()
    assert db_session.scalar(select(func.count()).select_from(AnswerEvent).where(AnswerEvent.student_id == "aluno-pedro")) == 0
    assert db_session.scalar(select(func.count()).select_from(StudentNodeState).where(StudentNodeState.student_id == "aluno-pedro")) == 0


def test_admin_cannot_enroll_without_consent_then_can_after_guardian_consents(api):
    admin = api.login("admin@escola.demo")
    turma = _class(api, admin, "6º A")
    res = api.client.post(f"/api/admin/turmas/{turma['id']}/alunos", json={"student_email": "pedro@aluno.demo"}, headers=admin)
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "consentimento_necessario"

    joao = api.login("joao@familia.demo")
    granted = api.client.post("/api/responsavel/filhos/aluno-pedro/consentimento", headers=joao).json()
    assert granted["consent"] is True

    res = api.client.post(f"/api/admin/turmas/{turma['id']}/alunos", json={"student_email": "pedro@aluno.demo"}, headers=admin)
    assert res.status_code == 201
    assert "Pedro Lima" in [m["name"] for m in res.json()["members"]]
    # agora o próprio aluno pode estudar
    pedro = api.login("pedro@aluno.demo")
    assert api.client.get("/api/alunos/aluno-pedro/progresso", headers=pedro).status_code == 200


def test_revoking_consent_stops_processing_and_leaves_classes(api):
    maria = api.login("maria@familia.demo")
    res = api.client.delete("/api/responsavel/filhos/aluno-lucas/consentimento", headers=maria).json()
    assert res["consent"] is False
    assert res["removed_from_classes"] == 1
    admin = api.login("admin@escola.demo")
    assert "Lucas Souza" not in [m["name"] for m in _class(api, admin, "7º B")["members"]]
    lucas = api.login("lucas@aluno.demo")
    assert api.client.get("/api/alunos/aluno-lucas/progresso", headers=lucas).status_code == 403


def test_only_the_childs_guardian_manages_consent(api):
    rita = api.login("rita@familia.demo")
    res = api.client.post("/api/responsavel/filhos/aluno-pedro/consentimento", headers=rita)
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "nao_e_responsavel"
    # e alunos/professores não acessam a área do responsável
    assert api.client.get("/api/responsavel/filhos", headers=api.login("prof.ana@escola.demo")).status_code == 403


def test_guardian_creates_child_account_under_their_own(api):
    rita = api.login("rita@familia.demo")
    res = api.client.post(
        "/api/responsavel/filhos",
        json={"name": "Clara Campos", "email": "clara@aluno.demo", "password": "segredo1", "grade": 6},
        headers=rita,
    )
    assert res.status_code == 201
    child = res.json()
    assert child["guardian_name"] == "Rita Campos"
    assert child["consent"] is False  # conta nasce sem consentimento
    names = [c["name"] for c in api.client.get("/api/responsavel/filhos", headers=rita).json()]
    assert "Clara Campos" in names
    dup = api.client.post(
        "/api/responsavel/filhos",
        json={"name": "Outra", "email": "clara@aluno.demo", "password": "segredo1", "grade": 6},
        headers=rita,
    )
    assert dup.status_code == 409


def test_guardian_registers_phone_then_generates_one_time_pairing_code(api, db_session):
    maria = api.login("maria@familia.demo")
    joao = api.login("joao@familia.demo")
    # Sem consentimento, o canal da criança também não pode ser preparado.
    assert api.client.put("/api/responsavel/filhos/aluno-pedro/whatsapp", json={"phone": "+55 91 98888-7777"}, headers=joao).status_code == 403

    response = api.client.put(
        "/api/responsavel/filhos/aluno-lucas/whatsapp", json={"phone": "+55 (91) 98888-7777"}, headers=maria
    )
    assert response.status_code == 200, response.text
    assert response.json() == {"configured": True, "status": "pendente", "phone": "+55••••••7777", "linked_at": None}
    assert db_session.get(WhatsAppContact, "aluno-lucas").phone_e164 == "+5591988887777"

    code = api.client.post("/api/responsavel/filhos/aluno-lucas/whatsapp/pareamento", headers=maria)
    assert code.status_code == 200
    assert code.json()["code"] in code.json()["instruction"]
    assert "expires_at" in code.json()
    assert api.client.get("/api/responsavel/filhos/aluno-lucas/whatsapp", headers=maria).json()["status"] == "pendente"


def test_phone_belongs_to_only_one_student_and_guardian_can_unlink(api):
    maria = api.login("maria@familia.demo")
    rita = api.login("rita@familia.demo")
    number = "+55 91 98888-7777"
    assert api.client.put("/api/responsavel/filhos/aluno-lucas/whatsapp", json={"phone": number}, headers=maria).status_code == 200
    new_child = api.client.post(
        "/api/responsavel/filhos", json={"name": "Clara Campos", "email": "clara2@aluno.demo", "password": "segredo1", "grade": 6}, headers=rita
    ).json()
    api.client.post(f"/api/responsavel/filhos/{new_child['id']}/consentimento", headers=rita)
    conflict = api.client.put(f"/api/responsavel/filhos/{new_child['id']}/whatsapp", json={"phone": number}, headers=rita)
    assert conflict.status_code == 422
    assert conflict.json()["detail"]["code"] == "telefone_invalido"
    assert api.client.delete("/api/responsavel/filhos/aluno-lucas/whatsapp", headers=maria).json()["configured"] is False


def test_class_cap_is_20(api):
    admin = api.login("admin@escola.demo")
    turma = api.client.post("/api/admin/turmas", json={"name": "8º C", "grade": 8}, headers=admin).json()
    rita = api.login("rita@familia.demo")
    for i in range(21):
        email = f"filho{i}@aluno.demo"
        child = api.client.post(
            "/api/responsavel/filhos",
            json={"name": f"Filho {i}", "email": email, "password": "segredo1", "grade": 8},
            headers=rita,
        ).json()
        api.client.post(f"/api/responsavel/filhos/{child['id']}/consentimento", headers=rita)
        res = api.client.post(f"/api/admin/turmas/{turma['id']}/alunos", json={"student_email": email}, headers=admin)
        if i < 20:
            assert res.status_code == 201, res.text
        else:
            assert res.status_code == 409
            assert "20" in res.json()["detail"]["message"]


def test_duplicate_enrollment_and_removal(api):
    admin = api.login("admin@escola.demo")
    turma = _class(api, admin, "7º B")
    res = api.client.post(f"/api/admin/turmas/{turma['id']}/alunos", json={"student_email": "lucas@aluno.demo"}, headers=admin)
    assert res.status_code == 409
    res = api.client.delete(f"/api/admin/turmas/{turma['id']}/alunos/aluno-lucas", headers=admin)
    assert "Lucas Souza" not in [m["name"] for m in res.json()["members"]]


def test_who_can_see_a_students_progress(api):
    path = "/api/alunos/aluno-lucas/progresso"
    assert api.client.get(path, headers=api.login("lucas@aluno.demo")).status_code == 200
    assert api.client.get(path, headers=api.login("maria@familia.demo")).status_code == 200
    assert api.client.get(path, headers=api.login("prof.ana@escola.demo")).status_code == 200  # é da turma 7º B
    assert api.client.get(path, headers=api.login("rita@familia.demo")).status_code == 403
    assert api.client.get(path, headers=api.login("admin@escola.demo")).status_code == 403
    assert api.client.get(path, headers=api.login("bia@aluno.demo")).status_code == 403
    # professor não vê aluno independente
    rafa = "/api/alunos/aluno-rafa/progresso"
    assert api.client.get(rafa, headers=api.login("prof.ana@escola.demo")).status_code == 403


def test_teacher_sees_own_classes(api):
    classes = api.client.get("/api/professor/turmas", headers=api.login("prof.ana@escola.demo")).json()
    assert {c["name"] for c in classes} == {"6º A", "7º B"}
    assert all(len(c["members"]) <= 20 for c in classes)
    assert all(m["consent"] for c in classes for m in c["members"])
