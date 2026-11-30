"""Geração de questões por LLM: verificação por código, fila do revisor e portão da aprovação."""

from sqlalchemy import select

from app import llm
from app.llm.base import LLMUnavailable, QuestionDraft
from app.llm.mock import MockProvider
from app.models import Question, QuestionReview
from app.services import graph_service, questions

NODE = "EF06MA07"


class ScriptedProvider(MockProvider):
    """Devolve rascunhos fixos (bons e ruins) para exercitar a verificação."""

    name = "roteiro"

    def __init__(self, drafts=None, fail=False):
        self.drafts, self.fail = drafts or [], fail
        self.calls = []

    def generate_questions(self, node, count, difficulty, examples):
        self.calls.append((node.node_id, count, difficulty, examples))
        if self.fail:
            raise LLMUnavailable("tempo de resposta esgotado")
        return self.drafts


GOOD = QuestionDraft("Quanto é 5/8 - 2/8?", "numerica", None, "3/8", "5/8 - 2/8 = 3/8. Resposta: 3/8", 2)
WRONG_KEY = QuestionDraft("Quanto é 1/3 + 1/3?", "numerica", None, "2/6", "Resposta: 2/6", 2)
BAD_MC = QuestionDraft("Qual destas frações é equivalente a 1/2?", "multipla_escolha", ("2/4", "1/3", "3/4"),
                       "4/8", "4/8 = 1/2. Resposta: 4/8", 3)


def _rev(api):
    return api.login("prof.ana@escola.demo")


def test_generation_requires_teacher(api):
    # A revisão de conteúdo é do professor; responsável e equipe não geram questões.
    for email in ("maria@familia.demo", "admin@escola.demo"):
        res = api.client.post("/api/revisao/questoes/gerar", json={"no": NODE}, headers=api.login(email))
        assert res.status_code == 403


def test_mock_generation_goes_to_review_and_not_to_students(api, db_session):
    rev = _rev(api)
    res = api.client.post("/api/revisao/questoes/gerar", json={"no": NODE, "quantidade": 3, "dificuldade": 2},
                          headers=rev)
    assert res.status_code == 200, res.text
    out = res.json()
    assert out["provider"] == "llm:mock" and out["in_review"] == 3 and out["auto_rejected"] == 0
    ids = [i["id"] for i in out["items"]]
    assert all(i["status"] == "em_revisao" and i["node"]["id"] == NODE and i["can_decide"] for i in out["items"])

    # nada em revisão entra na seleção nem na cobertura
    picked = {questions.pick(db_session, "aluno-bia", NODE, 2).id for _ in range(10)}
    assert not picked & set(ids)
    before = graph_service.coverage_report(db_session)[NODE]["questions"]

    # nem pode ser respondido por um aluno forjando o id
    bia = api.login("bia@aluno.demo")
    res = api.client.post("/api/estudo/responder", json={"question_id": ids[0], "response": "x", "context": "estudo"},
                          headers=bia)
    assert res.status_code == 404

    listed = api.client.get("/api/revisao/questoes/geradas?status=em_revisao", headers=rev).json()
    assert {i["id"] for i in listed} == set(ids)

    # aprovar -> entra no banco com a origem registrada
    res = api.client.post(f"/api/revisao/questoes/geradas/{ids[0]}/decidir", json={"status": "aprovado"}, headers=rev)
    assert res.status_code == 200 and res.json()["status"] == "aprovado"
    assert "validado por educador" in res.json()["source"]
    db_session.expire_all()
    assert graph_service.coverage_report(db_session)[NODE]["questions"] == before + 1

    # rejeitar exige justificativa; decisão é única
    res = api.client.post(f"/api/revisao/questoes/geradas/{ids[1]}/decidir", json={"status": "rejeitada"}, headers=rev)
    assert res.status_code == 422
    res = api.client.post(f"/api/revisao/questoes/geradas/{ids[1]}/decidir",
                          json={"status": "rejeitada", "justificativa": "Distratores fracos demais."}, headers=rev)
    assert res.json()["status"] == "rejeitada"
    res = api.client.post(f"/api/revisao/questoes/geradas/{ids[0]}/decidir", json={"status": "rejeitada",
                          "justificativa": "Mudei de ideia sobre esta."}, headers=rev)
    assert res.status_code == 422


def test_code_verification_rejects_wrong_keys_and_duplicates(api, db_session):
    provider = ScriptedProvider([GOOD, WRONG_KEY, BAD_MC, GOOD])
    llm.set_provider(provider)
    try:
        res = api.client.post("/api/revisao/questoes/gerar", json={"no": NODE, "quantidade": 4}, headers=_rev(api))
    finally:
        llm.set_provider(None)
    assert res.status_code == 200, res.text
    out = res.json()
    status = [(i["stem"], i["status"]) for i in out["items"]]
    assert status == [(GOOD.stem, "em_revisao"), (WRONG_KEY.stem, "reprovada_verificacao"),
                      (BAD_MC.stem, "reprovada_verificacao"), (GOOD.stem, "reprovada_verificacao")]
    problems = [i["problems"] for i in out["items"]]
    assert any("o código calculou 2/3" in p for p in problems[1])
    assert "o gabarito não é exatamente uma das alternativas" in problems[2]
    assert "questão repetida (já existe no banco)" in problems[3]
    assert out["items"][1]["can_decide"] is False

    # o prompt recebe as questões que já existem, para não repetir
    node_id, count, difficulty, examples = provider.calls[0]
    assert (node_id, count, difficulty) == (NODE, 4, None) and examples

    # reprovadas na verificação não podem ser aprovadas pelo revisor
    bad_id = out["items"][1]["id"]
    res = api.client.post(f"/api/revisao/questoes/geradas/{bad_id}/decidir", json={"status": "aprovado"},
                          headers=_rev(api))
    assert res.status_code == 422
    rows = db_session.scalars(select(QuestionReview)).all()
    assert {r.generated_by for r in rows} == {"llm:roteiro"}
    assert db_session.get(Question, bad_id).status == "reprovada_verificacao"


def test_provider_outage_returns_503_and_creates_nothing(api, db_session):
    llm.set_provider(ScriptedProvider(fail=True))
    try:
        res = api.client.post("/api/revisao/questoes/gerar", json={"no": NODE}, headers=_rev(api))
    finally:
        llm.set_provider(None)
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "llm_indisponivel"
    assert db_session.scalars(select(QuestionReview)).all() == []


def test_request_limits(api):
    rev = _rev(api)
    assert api.client.post("/api/revisao/questoes/gerar", json={"no": "EF99XX99"}, headers=rev).status_code == 404
    assert api.client.post("/api/revisao/questoes/gerar", json={"no": NODE, "quantidade": 50},
                           headers=rev).status_code == 422
    assert api.client.post("/api/revisao/questoes/gerar", json={"no": NODE, "dificuldade": 9},
                           headers=rev).status_code == 422
