"""Ciclo do aluno ponta a ponta pela API: nivelamento, estudo, diagnóstico, revisão e conteúdo."""

import pytest
from sqlalchemy import select

from app import llm
from app.models import ContentItem, Question
from app.seed.run import seed_all
from app.services import learning


def answer_for(db, question_id: str, right: bool) -> str:
    q = db.get(Question, question_id)
    if right:
        return q.answer
    if q.options:
        return next(o for o in q.options if o != q.answer)
    return "999999"


# --- nivelamento ---------------------------------------------------------------

def test_new_student_must_do_placement_first(api):
    bia = api.login("bia@aluno.demo")
    nxt = api.client.get("/api/estudo/proximo", headers=bia).json()
    assert nxt["kind"] == "nivelamento_pendente"


def test_quick_placement_flow_builds_the_trail(api, db_session):
    bia = api.login("bia@aluno.demo")
    state = api.client.post("/api/nivelamento/iniciar", json={"rapido": True}, headers=bia).json()
    assert state["total"] == 10 and state["quick"] is True
    from app.services import graph_service

    first = graph_service.load(db_session).graph.nodes[state["node"]["id"]]
    assert first.grade_distance(6) == 0  # começa no ano escolar da aluna
    assert "answer" not in state["question"]  # gabarito nunca vai para o aluno
    summary = None
    i = 0
    while state["question"]:
        res = api.client.post(
            "/api/nivelamento/responder",
            json={"question_id": state["question"]["id"], "response": answer_for(db_session, state["question"]["id"], i % 3 != 2)},
            headers=bia,
        ).json()
        state = res["state"]
        summary = res.get("summary") or summary
        i += 1
    assert i == 10
    assert state["status"] == "concluido"
    assert summary["answered"] == 10
    progress = api.client.get("/api/alunos/aluno-bia/progresso", headers=bia).json()
    provisional = [n for n, v in progress["nodes"].items() if v["provisional"]]
    assert provisional, "acertos no nivelamento viram nós provisoriamente concluídos"
    assert all(progress["nodes"][n]["confidence"] == "baixa" for n in provisional)
    # agora o estudo começa
    assert api.client.get("/api/estudo/proximo", headers=bia).json()["kind"] == "questao"
    # e não dá para refazer o nivelamento
    assert api.client.post("/api/nivelamento/iniciar", json={"rapido": True}, headers=bia).status_code == 422


def test_placement_rejects_wrong_question(api):
    bia = api.login("bia@aluno.demo")
    api.client.post("/api/nivelamento/iniciar", json={"rapido": True}, headers=bia)
    res = api.client.post("/api/nivelamento/responder", json={"question_id": "EF09MA14-q1", "response": "5"}, headers=bia)
    assert res.status_code == 422


def test_placement_requires_consent(api):
    pedro = api.login("pedro@aluno.demo")
    res = api.client.post("/api/nivelamento/iniciar", json={"rapido": True}, headers=pedro)
    assert res.status_code == 403


# --- estudo + diagnóstico + revisão (seed com histórico) ----------------------------

@pytest.fixture
def lucas(client, db_session):
    """Banco com histórico simulado: Lucas tem uma seção de revisão aberta (frações -> equações)."""
    from app import db as dbmod

    dbmod.drop_schema()
    dbmod.create_schema()
    with dbmod.SessionLocal() as s:
        seed_all(s, simulate=True)
    res = client.post("/api/auth/login", json={"email": "lucas@aluno.demo", "password": "demo123"})
    return {"Authorization": f"Bearer {res.json()['token']}"}


def test_open_review_comes_first_and_climbs_back_to_target(client, lucas, db_session):
    review = client.get("/api/estudo/revisao", headers=lucas).json()
    assert review["status"] == "revisao"
    assert review["target"]["id"] == "EF07MA18"
    assert [s["node_id"] for s in review["steps"]][-1] == "EF07MA18"
    assert review["gaps"][0]["chapter"] == "Números"  # lacuna em outro capítulo

    seen_kinds = []
    for _ in range(12):
        act = client.get("/api/estudo/proximo", headers=lucas).json()
        if act["kind"] not in ("revisao", "retorno"):
            break
        seen_kinds.append(act["kind"])
        assert act["banner"]
        if act["kind"] == "revisao":
            assert act["explanation"]["label"]  # explicação com rótulo de confiança
        res = client.post("/api/estudo/responder", json={
            "question_id": act["question"]["id"], "response": answer_for(db_session, act["question"]["id"], True),
            "context": "revisao"}, headers=lucas).json()
        assert res["correct"]
    assert seen_kinds[-1] == "retorno" and "revisao" in seen_kinds
    assert client.get("/api/estudo/revisao", headers=lucas).json() is None


def test_wrong_answer_triggers_diagnosis_with_probes(client, lucas, db_session):
    # termina a revisão aberta primeiro
    for _ in range(12):
        act = client.get("/api/estudo/proximo", headers=lucas).json()
        if act["kind"] not in ("revisao", "retorno"):
            break
        client.post("/api/estudo/responder", json={"question_id": act["question"]["id"],
                    "response": answer_for(db_session, act["question"]["id"], True), "context": "revisao"}, headers=lucas)
    # erra uma questão de Pitágoras (pré-requisitos em Geometria e Álgebra)
    res = client.post("/api/estudo/responder", json={"question_id": "EF09MA14-q2", "response": "1", "context": "estudo"},
                      headers=lucas).json()
    assert res["correct"] is False
    assert res["expected"] == "12"
    assert res["updates"][0]["after"] < res["updates"][0]["before"]
    if res["diagnosis_started"]:
        act = client.get("/api/estudo/proximo", headers=lucas).json()
        assert act["kind"] in ("sondagem", "revisao")
        if act["kind"] == "sondagem":
            assert act["context"] == "diagnostico"
            assert act["node"]["id"] in {"EF07MA24", "EF07MA18"}
            # resposta fora de ordem é recusada
            bad = client.post("/api/estudo/responder", json={"question_id": "EF06MA01-q1", "response": "0,5",
                              "context": "diagnostico"}, headers=lucas)
            assert bad.status_code == 422
    else:
        assert res["diagnosis"] is None


def test_correct_answer_raises_mastery_and_gives_xp(api, db_session):
    rafa = api.login("rafa@aluno.demo")
    before = learning.masteries(db_session, "aluno-rafa")["EF06MA01"]
    res = api.client.post("/api/estudo/responder", json={"question_id": "EF06MA01-q3", "response": "2,03"},
                          headers=rafa).json()
    assert res["correct"] and res["xp_gained"] >= 10
    assert res["updates"][0]["after"] > before


def test_practice_on_locked_node_is_refused_with_missing_prereqs(api, db_session):
    from app.models import StudentProfile

    rafa = api.login("rafa@aluno.demo")
    assert api.client.get("/api/estudo/proximo?no=EF09MA14", headers=rafa).json()["kind"] == "nivelamento_pendente"
    db_session.get(StudentProfile, "aluno-rafa").placement_status = "concluido"  # seed leve: sem nivelamento
    db_session.commit()
    act = api.client.get("/api/estudo/proximo?no=EF09MA14", headers=rafa).json()
    assert act["kind"] == "bloqueado"
    assert {m["id"] for m in act["missing"]} == {"EF07MA24", "EF07MA18"}
    assert api.client.get("/api/estudo/proximo?no=EF06MA01", headers=rafa).json()["kind"] == "questao"


# --- conteúdo e rótulos --------------------------------------------------------

def test_node_page_shows_label_example_and_prereqs(api, db_session):
    rafa = api.login("rafa@aluno.demo")
    page = api.client.get("/api/estudo/nos/EF07MA18", headers=rafa).json()
    assert page["explanation"]["label"] in {
        "Aprovado", "Gerado por IA, pode conter erros", "Gerado por IA e validado por um profissional"}
    assert page["example"]["label"] == "Aprovado"
    assert {p["id"] for p in page["prerequisite_status"]} == {"EF07MA13", "EF06MA10", "EF07MA04"}
    assert page["can_practice"] is False  # Rafael ainda não fez nada: equações bloqueadas


def test_generated_variant_is_created_once_and_reused(api, db_session):
    h1 = api.login("rafa@aluno.demo")
    h2 = api.login("lucas@aluno.demo")
    first = api.client.get("/api/conteudo/EF06MA03/explicacao?variante=aprofundada", headers=h1).json()
    assert first["trust"] == "gerado_nao_validado"
    assert first["label"] == "Gerado por IA, pode conter erros"
    second = api.client.get("/api/conteudo/EF06MA03/explicacao?variante=aprofundada", headers=h2).json()
    assert second["id"] == first["id"]
    rows = db_session.scalars(select(ContentItem).where(ContentItem.node_id == "EF06MA03",
                                                         ContentItem.variant == "aprofundada")).all()
    assert len(rows) == 1 and rows[0].usage_count == 2


class WrongMathProvider:
    name = "defeituoso"

    def generate_explanation(self, node, variant):
        return f"{node.approved_text} Por exemplo, 2 + 2 = 5."


def test_failed_grounding_falls_back_to_approved_variant(api, db_session):
    llm.set_provider(WrongMathProvider())
    try:
        rafa = api.login("rafa@aluno.demo")
        res = api.client.get("/api/conteudo/EF06MA05/explicacao?variante=curta", headers=rafa).json()
    finally:
        llm.set_provider(None)
    assert res["fallback"] is True
    assert res["variant"] == "padrao" and res["trust"] == "aprovado"
    rejected = db_session.scalar(select(ContentItem).where(ContentItem.node_id == "EF06MA05", ContentItem.variant == "curta"))
    assert rejected.trust == "rejeitado" and "2 + 2 = 5" in rejected.notes


def test_flag_content(api):
    rafa = api.login("rafa@aluno.demo")
    page = api.client.get("/api/estudo/nos/EF06MA01", headers=rafa).json()
    res = api.client.post("/api/conteudo/sinalizar", json={"content_item_id": page["explanation"]["id"],
                          "reason": "acho que o exemplo está confuso"}, headers=rafa)
    assert res.status_code == 201
    assert api.client.post("/api/conteudo/sinalizar", json={}, headers=rafa).status_code == 422


def test_tutor_is_reserved_entry_point(api):
    res = api.client.post("/api/tutor", json={"message": "oi"}, headers=api.login("rafa@aluno.demo"))
    assert res.status_code == 501
    assert res.json()["detail"]["code"] == "tutor_indisponivel"


def test_dashboard_has_rpg_bars_and_radar_data(api):
    lucas = api.login("lucas@aluno.demo")
    dash = api.client.get("/api/alunos/aluno-lucas/painel", headers=lucas).json()
    assert len(dash["chapters"]) == 9
    assert all(1 <= c["rank"]["level"] <= 10 for c in dash["chapters"])
    assert dash["level"]["level"] >= 1
    # responsável também vê o painel do filho
    assert api.client.get("/api/alunos/aluno-lucas/painel", headers=api.login("maria@familia.demo")).status_code == 200
