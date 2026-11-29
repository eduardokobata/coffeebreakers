"""Tarefas do professor: criação (formulário e upload/OCR), portão de consentimento, respostas e BKT."""

from sqlalchemy import select

from app.models import HomeworkItem

NODE_EQ = {"node_id": "EF07MA18", "weight": 2}
NODE_FR = {"node_id": "EF06MA10", "weight": 1}


def item(**overrides):
    base = {"stem": "Resolva: x + 1/2 = 1. Quanto vale x?", "kind": "numerica", "answer": "1/2",
            "difficulty": 3, "skills": [NODE_EQ, NODE_FR]}
    return base | overrides


def create(api, headers, **overrides):
    body = {"title": "Tarefa de teste", "class_id": "turma-7b", "items": [item()]} | overrides
    return api.client.post("/api/professor/tarefas", json=body, headers=headers)


def test_teacher_creates_homework_for_class_with_consented_students_only(api):
    ana = api.login("prof.ana@escola.demo")
    # um responsável da turma retira o consentimento antes da tarefa
    larissa_guardian = api.login("resp.larissa.cardoso@familia.demo")
    api.client.delete("/api/responsavel/filhos/aluno-larissa-cardoso/consentimento", headers=larissa_guardian)
    res = create(api, ana)
    assert res.status_code == 201, res.text
    hw = res.json()
    names = {s["name"] for s in hw["students"]}
    assert "Larissa Cardoso" not in names and "Lucas Souza" in names
    assert hw["label"] == "Conteúdo do professor"
    assert hw["questions"][0]["skills"][0] == {"node_id": "EF07MA18", "title": "Equações do 1º grau", "weight": 2}
    assert any(h["title"] == "Tarefa de teste" for h in api.client.get("/api/professor/tarefas", headers=ana).json())


def test_validation_rules(api):
    ana = api.login("prof.ana@escola.demo")
    cases = [
        item(skills=[{"node_id": "EF07MA18", "weight": 3}]),  # peso só 1 ou 2
        item(answer=""),  # sem gabarito
        item(kind="multipla_escolha", options=["a", "b"], answer="c"),  # gabarito fora das alternativas
        item(skills=[{"node_id": "EF99XX99", "weight": 1}]),
        item(skills=[NODE_EQ, {"node_id": "EF67LP33", "weight": 1}]),  # disciplinas misturadas
        item(answer="dois"),  # numérica inválida
    ]
    for bad in cases:
        res = create(api, ana, items=[bad])
        assert res.status_code == 422, bad
    assert create(api, ana, items=[]).status_code == 422
    # só alunos das próprias turmas
    res = create(api, ana, class_id=None, student_ids=["aluno-rafa"])
    assert res.status_code == 403


def test_upload_returns_draft_without_answers(api):
    ana = api.login("prof.ana@escola.demo")
    text = "1. Quanto é 3 + 4?\n2) Qual é maior?\na) 1/2\nb) 1/3\n"
    res = api.client.post("/api/professor/tarefas/upload", files={"file": ("lista.txt", text.encode(), "text/plain")},
                          headers=ana).json()
    assert res["simulated"] is False
    assert [i["kind"] for i in res["items"]] == ["numerica", "multipla_escolha"]
    assert res["items"][1]["options"] == ["1/2", "1/3"]
    assert all(i["answer"] is None for i in res["items"])  # a IA nunca escreve gabarito

    photo = api.client.post("/api/professor/tarefas/upload", files={"file": ("foto.jpg", b"\xff\xd8\xff", "image/jpeg")},
                            headers=ana).json()
    assert photo["simulated"] is True and len(photo["items"]) == 3

    # o professor confirma, escolhe habilidade e informa gabarito
    draft = photo["items"][1] | {"answer": "3/4", "skills": [{"node_id": "EF06MA10", "weight": 1}]}
    ok = create(api, ana, items=[draft], source="upload", ocr_text=photo["ocr_text"])
    assert ok.status_code == 201
    assert ok.json()["source"] == "upload"
    no_answer = create(api, ana, items=[photo["items"][0] | {"skills": [NODE_FR]}], source="upload")
    assert no_answer.status_code == 422


def test_student_answers_homework_and_bkt_uses_weights(api, db_session):
    ana = api.login("prof.ana@escola.demo")
    hw = create(api, ana).json()
    lucas = api.login("lucas@aluno.demo")
    mine = api.client.get("/api/aluno/tarefas", headers=lucas).json()
    entry = next(h for h in mine if h["id"] == hw["id"])
    assert entry["answered"] == 0 and entry["teacher"] == "Ana Ribeiro"
    detail = api.client.get(f"/api/aluno/tarefas/{hw['id']}", headers=lucas).json()
    q = detail["questions"][0]
    assert q["expected"] is None and "answer" not in q  # gabarito só depois de responder

    res = api.client.post(f"/api/aluno/tarefas/{hw['id']}/itens/{q['id']}/responder", json={"response": "0,5"},
                          headers=lucas).json()
    assert res["correct"] is True
    gains = {u["node_id"]: u["after"] - u["before"] for u in res["updates"]}
    assert set(gains) == {"EF07MA18", "EF06MA10"}
    again = api.client.post(f"/api/aluno/tarefas/{hw['id']}/itens/{q['id']}/responder", json={"response": "0,5"},
                            headers=lucas)
    assert again.status_code == 422
    detail = api.client.get(f"/api/aluno/tarefas/{hw['id']}", headers=lucas).json()
    assert detail["questions"][0]["expected"] == "1/2" and detail["questions"][0]["correct"] is True

    teacher_view = api.client.get(f"/api/professor/tarefas/{hw['id']}", headers=ana).json()
    assert teacher_view["questions"][0]["results"]["aluno-lucas"]["correct"] is True
    assert teacher_view["completed"] == 1


def test_wrong_homework_answer_can_open_diagnosis(api):
    ana = api.login("prof.ana@escola.demo")
    hw = create(api, ana).json()
    mateus = api.login("mateus.teixeira@aluno.demo")
    qid = hw["questions"][0]["id"]
    res = api.client.post(f"/api/aluno/tarefas/{hw['id']}/itens/{qid}/responder", json={"response": "9"},
                          headers=mateus).json()
    assert res["correct"] is False and res["expected"] == "1/2"
    assert res["diagnosis"] is not None  # erro na habilidade de maior peso (equações) abre o diagnóstico
    assert res["diagnosis"]["target"]["id"] == "EF07MA18"


def test_student_outside_targets_cannot_see_homework(api, db_session):
    ana = api.login("prof.ana@escola.demo")
    hw = create(api, ana).json()
    rafa = api.login("rafa@aluno.demo")
    assert api.client.get(f"/api/aluno/tarefas/{hw['id']}", headers=rafa).status_code == 404
    item_id = db_session.scalars(select(HomeworkItem.id).where(HomeworkItem.homework_id == hw["id"])).first()
    res = api.client.post(f"/api/aluno/tarefas/{hw['id']}/itens/{item_id}/responder", json={"response": "1"}, headers=rafa)
    assert res.status_code == 404
