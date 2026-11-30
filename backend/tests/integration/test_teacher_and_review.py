"""Painel da turma, fila de revisão e propostas do mantenedor (com o seed completo, histórico simulado)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import db as dbmod
from app.main import app
from app.models import ContentFlag, GraphChangeProposal, Question
from app.seed.run import seed_all
from app.services import questions
from tests.integration.conftest import fresh_schema


@pytest.fixture(scope="module")
def full():
    fresh_schema()
    with dbmod.SessionLocal() as s:
        seed_all(s, simulate=True)
    client = TestClient(app)

    def login(email):
        res = client.post("/api/auth/login", json={"email": email, "password": "demo123"})
        return {"Authorization": f"Bearer {res.json()['token']}"}

    return client, login


def test_class_dashboard_heatmap_and_gaps(full):
    client, login = full
    ana = login("prof.ana@escola.demo")
    dash = client.get("/api/professor/turmas/turma-7b/painel", headers=ana).json()
    assert dash["class"]["consented"] == 8
    assert len(dash["chapters"]) == 9
    lucas = next(s for s in dash["students"] if s["name"] == "Lucas Souza")
    assert set(lucas["chapters"]) == {c["id"] for c in dash["chapters"]}
    assert lucas["open_review"] == "EF07MA18"
    assert lucas["days_since_last_activity"] == 2
    gap_nodes = {g["node_id"] for g in dash["gaps"]}
    assert {"EF06MA07", "EF06MA10"} & gap_nodes  # a lacuna do Lucas aparece em destaque
    assert all(g["count"] == len(g["students"]) for g in dash["gaps"])
    assert dash["homeworks"][0]["started"] >= 1


def test_class_dashboard_reading_tools_for_large_classes(full):
    client, login = full
    dash = client.get("/api/professor/turmas/turma-7b/painel", headers=login("prof.ana@escola.demo")).json()
    n = dash["class"]["consented"]
    # Dispersão por capítulo: média entre mínimo e máximo.
    for c in dash["chapters"]:
        assert c["min"] <= c["class_mastery"] <= c["max"]
        assert 0 <= c["below_low"] <= n
    # Regularidade semanal cobre todos os alunos, em faixas.
    assert sum(b["students"] for b in dash["regularity"]) == n
    # Concentração por habilidade: ordenada pelo volume, com percentual da turma.
    counts = [sk["count"] for sk in dash["skills"]]
    assert counts == sorted(counts, reverse=True)
    assert all(abs(sk["share"] - sk["count"] / n) < 0.01 and len(sk["people"]) == sk["count"] for sk in dash["skills"])
    # Gargalo de pré-requisito: a base de frações trava equações (entre capítulos) para o Lucas.
    bases = {b["base"]["id"]: b for b in dash["bottlenecks"]}
    assert {"EF06MA07", "EF06MA10"} & set(bases)
    some = next(iter(b for b in dash["bottlenecks"] if b["base"]["id"] in {"EF06MA07", "EF06MA10"}))
    assert any(t["id"] == "EF07MA18" for t in some["targets"]) and some["cross_chapter"]
    # Aluno em risco nunca está em reforço nem com revisão aberta.
    for s in dash["students"]:
        if s["at_risk"]:
            assert s["remediation_nodes"] == 0 and not s["open_review"] and s["risk_nodes"] > 0
        assert 0 <= s["active_days_week"] <= 7
        assert all(x["attempts"] >= dash["thresholds"]["stuck_attempts"] for x in s["stuck"])
    adherence = dash["homework_adherence"]
    assert adherence["assigned"] == sum(h["targets"] for h in dash["homeworks"])
    assert dash["status"]["placement_done"] + dash["status"]["placement_pending"] == n


def test_teacher_cannot_open_other_classes(full):
    client, login = full
    admin = login("admin@escola.demo")
    other = client.post("/api/admin/turmas", json={"name": "9º Z", "grade": 9}, headers=admin).json()
    assert client.get(f"/api/professor/turmas/{other['id']}/painel", headers=login("prof.ana@escola.demo")).status_code == 404
    assert client.get("/api/professor/turmas/turma-7b/painel", headers=login("lucas@aluno.demo")).status_code == 403


def test_review_queue_orders_by_flags_then_usage(full):
    client, login = full
    q = client.get("/api/revisao/fila", headers=login("prof.ana@escola.demo")).json()
    content = q["content"]
    assert content[0]["node"]["id"] == "EF06MA05" and len(content[0]["flags"]) == 2
    generated = [c for c in content if not c["flags"]]
    assert [c["usage_count"] for c in generated] == sorted((c["usage_count"] for c in generated), reverse=True)
    approved_flagged = next(c for c in content if c["trust"] == "aprovado")
    assert approved_flagged["can_change"] is False
    assert q["questions"][0]["id"] == "EF07MA17-q3"
    assert q["auto_rejected"] and "0,8" in q["auto_rejected"][0]["notes"]
    assert client.get("/api/revisao/fila", headers=login("maria@familia.demo")).status_code == 403


def test_validate_and_reject_generated_content(full):
    client, login = full
    rev = login("prof.ana@escola.demo")
    content = client.get("/api/revisao/fila", headers=rev).json()["content"]
    flagged = content[0]
    res = client.post(f"/api/revisao/conteudo/{flagged['id']}/validar", headers=rev).json()
    assert res["label"] == "Gerado por IA e validado por um profissional"
    with dbmod.SessionLocal() as s:
        assert all(f.resolved for f in s.scalars(select(ContentFlag).where(ContentFlag.content_item_id == flagged["id"])).all())

    other = next(c for c in content if c["can_change"] and c["id"] != flagged["id"])
    assert client.post(f"/api/revisao/conteudo/{other['id']}/rejeitar", json={"justificativa": "ruim"},
                       headers=rev).status_code == 422  # justificativa curta demais
    ok = client.post(f"/api/revisao/conteudo/{other['id']}/rejeitar",
                     json={"justificativa": "Explicação confunde múltiplo com divisor."}, headers=rev)
    assert ok.json()["trust"] == "rejeitado"

    approved = next(c for c in content if c["trust"] == "aprovado")
    res = client.post(f"/api/revisao/conteudo/{approved['id']}/rejeitar",
                      json={"justificativa": "Tentando mudar conteúdo aprovado."}, headers=rev)
    assert res.status_code == 422  # conteúdo aprovado não muda durante o protótipo
    flag_id = approved["flags"][0]["id"]
    assert client.post(f"/api/revisao/sinalizacoes/{flag_id}/resolver", json={"justificativa": "Exemplo conferido; está correto."},
                       headers=rev).json()["resolved"] is True


def test_suspended_question_leaves_selection(full):
    client, login = full
    rev = login("prof.ana@escola.demo")
    res = client.post("/api/revisao/questoes/EF07MA17-q3/suspender",
                      json={"justificativa": "Revisar redação sobre grandezas inversas."}, headers=rev).json()
    assert res["status"] == "suspensa"
    with dbmod.SessionLocal() as s:
        assert s.get(Question, "EF07MA17-q3").status == "suspensa"
        picked = {questions.pick(s, "aluno-rafa", "EF07MA17", 4).id for _ in range(3)}
        assert "EF07MA17-q3" not in picked


def test_package_decision_requires_justification_on_rejection(full):
    client, login = full
    rev = login("prof.ana@escola.demo")
    pkgs = client.get("/api/revisao/pacotes", headers=rev).json()
    assert len(pkgs) == 41 and all(p["status"] == "aprovado" for p in pkgs)
    assert client.post("/api/revisao/pacotes/EF69LP05/decidir", json={"status": "rejeitado"}, headers=rev).status_code == 422
    ok = client.post("/api/revisao/pacotes/EF69LP05/decidir",
                     json={"status": "rejeitado", "justificativa": "Faltam exemplos de charges atuais."}, headers=rev)
    assert ok.json()["status"] == "rejeitado"
    pkg = next(p for p in client.get("/api/revisao/pacotes", headers=rev).json() if p["node"]["id"] == "EF69LP05")
    assert pkg["status"] == "rejeitado" and pkg["justification"].startswith("Faltam")


def test_minigame_variant_review(full):
    client, login = full
    rev = login("prof.ana@escola.demo")
    games = client.get("/api/revisao/fila", headers=rev).json()["minigames"]
    assert games, "a simulação gera variações novas por código"
    res = client.post(f"/api/revisao/minijogos/{games[0]['id']}/decidir", json={"status": "aprovado"}, headers=rev).json()
    assert res["trust"] == "gerado_validado"


def test_graph_proposals_are_reviewed_but_never_applied(full):
    client, login = full
    rev = login("prof.ana@escola.demo")
    props = client.get("/api/revisao/propostas", headers=rev).json()
    assert props, "o seed roda o mantenedor do grafo"
    before = len(props)
    again = client.post("/api/revisao/propostas/gerar", headers=rev).json()
    assert again == {"from_diagnoses": 0, "from_llm": 0}  # não duplica propostas pendentes
    assert len(client.get("/api/revisao/propostas", headers=rev).json()) == before
    p = props[0]
    assert client.post(f"/api/revisao/propostas/{p['id']}/decidir", json={"status": "rejeitada"}, headers=rev).status_code == 422
    res = client.post(f"/api/revisao/propostas/{p['id']}/decidir", json={"status": "aprovada"}, headers=rev).json()
    assert res == {"id": p["id"], "status": "aprovada", "applied": False}
    with dbmod.SessionLocal() as s:
        assert s.get(GraphChangeProposal, p["id"]).applied is False
    grafo = client.get("/api/grafo/nos/" + p["dependent"]["id"], headers=rev).json()
    assert p["prerequisite"]["id"] not in {x["id"] for x in grafo["prerequisites"]}  # grafo-base intacto
