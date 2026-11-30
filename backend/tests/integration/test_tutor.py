"""Tira-dúvidas com IA depois de um erro no quiz (POST /api/tutor)."""

import pytest

from app import llm
from app.agents.tutor import AI_NOTICE
from app.config import get_settings
from app.llm.base import LLMUnavailable
from app.models import Question


QUESTION = "EF06MA01-q11"  # múltipla escolha: "0,7" ou "0,65"


def _wrong_answer(api, db, headers, question_id: str = QUESTION) -> dict:
    q = db.get(Question, question_id)
    wrong = next(o for o in q.options if o != q.answer)
    res = api.client.post("/api/estudo/responder", json={
        "question_id": q.id, "response": wrong, "context": "estudo"}, headers=headers).json()
    assert res["correct"] is False
    return {"question": q, "wrong": wrong}


def _ask(api, headers, question_id, message="Por que eu errei?", history=()):
    return api.client.post("/api/tutor", json={"question_id": question_id, "message": message,
                                               "history": list(history)}, headers=headers)


@pytest.fixture
def rafa(api):
    return api.login("rafa@aluno.demo")


def test_tutor_explains_the_wrong_answer(api, db_session, rafa):
    attempt = _wrong_answer(api, db_session, rafa)
    res = _ask(api, rafa, attempt["question"].id)
    assert res.status_code == 200, res.text
    body = res.json()
    # a resposta do aluno vem do registro da tentativa, e a explicação traz o gabarito com o porquê
    assert attempt["wrong"] in body["reply"] and attempt["question"].answer in body["reply"]
    assert body["label"] and body["node_id"] in {s.node_id for s in attempt["question"].skills}

    follow = _ask(api, rafa, attempt["question"].id, "Não entendi, explica de outro jeito",
                  [{"role": "aluno", "text": "Por que eu errei?"}, {"role": "tutor", "text": body["reply"]}]).json()
    assert follow["reply"] != body["reply"]


def test_tutor_only_opens_after_a_wrong_answer(api, db_session, rafa):
    res = _ask(api, rafa, QUESTION)
    assert res.status_code == 422  # ainda não respondeu: o tutor não vira atalho para o gabarito
    assert _ask(api, rafa, "nao-existe").status_code == 404
    assert _ask(api, rafa, QUESTION, message="   ").status_code == 422
    # acertou depois de errar: a última tentativa vale, o tutor fecha
    _wrong_answer(api, db_session, rafa)
    q = db_session.get(Question, QUESTION)
    api.client.post("/api/estudo/responder", json={"question_id": QUESTION, "response": q.answer,
                                                   "context": "estudo"}, headers=rafa)
    assert _ask(api, rafa, QUESTION).status_code == 422


def test_tutor_is_student_only(api):
    res = _ask(api, api.login("prof.ana@escola.demo"), "x")
    assert res.status_code == 403


def test_tutor_limits_questions_per_item(api, db_session, rafa):
    attempt = _wrong_answer(api, db_session, rafa)
    history = [{"role": "aluno", "text": "e agora?"}, {"role": "tutor", "text": "..."}] * get_settings().tutor_max_messages
    assert _ask(api, rafa, attempt["question"].id, history=history).status_code == 422


class DownProvider:
    name = "fora"

    def tutor_reply(self, ctx, history, message):
        raise LLMUnavailable("sem conexão")


class UnsafeProvider:
    name = "inseguro"

    def tutor_reply(self, ctx, history, message):
        return "Veja em https://exemplo.com.br. E lembre: 2 + 2 = 5."


@pytest.mark.parametrize("provider", [DownProvider(), UnsafeProvider()])
def test_tutor_falls_back_to_guided_explanation(api, db_session, rafa, provider):
    attempt = _wrong_answer(api, db_session, rafa)
    llm.set_provider(provider)
    try:
        body = _ask(api, rafa, attempt["question"].id).json()
    finally:
        llm.set_provider(None)
    assert body["fallback"] is True and body["generated_by"] == "padrao"
    assert "https://" not in body["reply"] and "2 + 2 = 5" not in body["reply"]
    assert attempt["question"].answer in body["reply"]


def test_tutor_uses_real_provider_reply_when_it_passes_checks(api, db_session, rafa):
    attempt = _wrong_answer(api, db_session, rafa)

    class GoodProvider:
        name = "bom"
        seen = None

        def tutor_reply(self, ctx, history, message):
            GoodProvider.seen = ctx
            return "**Quase!** Vamos pensar juntos: 3 + 4 = 7."

    llm.set_provider(GoodProvider())
    try:
        body = _ask(api, rafa, attempt["question"].id).json()
    finally:
        llm.set_provider(None)
    assert body == {**body, "fallback": False, "generated_by": "llm:bom",
                    "reply": f"Quase! Vamos pensar juntos: 3 + 4 = 7.\n\n{AI_NOTICE}"}
    assert GoodProvider.seen.student_response == attempt["wrong"]
    assert GoodProvider.seen.expected == attempt["question"].answer


def test_tutor_can_be_disabled(api, db_session, rafa, monkeypatch):
    attempt = _wrong_answer(api, db_session, rafa)
    monkeypatch.setattr(get_settings(), "tutor_enabled", False)
    res = _ask(api, rafa, attempt["question"].id)
    assert res.status_code == 501 and res.json()["detail"]["code"] == "tutor_indisponivel"


class RecordingProvider:
    name = "gravador"

    def __init__(self):
        self.calls = []

    def tutor_reply(self, ctx, history, message):
        self.calls.append((list(history), message))
        return "Vamos pensar juntos na questão."


@pytest.mark.parametrize("shortcut", ["Explica de outro jeito", "Me dá um exemplo", "me da um exemplo!"])
def test_tutor_shortcuts_are_deterministic_even_with_llm(api, db_session, rafa, shortcut):
    attempt = _wrong_answer(api, db_session, rafa)
    provider = RecordingProvider()
    llm.set_provider(provider)
    try:
        first = _ask(api, rafa, attempt["question"].id, shortcut).json()
        again = _ask(api, rafa, attempt["question"].id, shortcut,
                     [{"role": "aluno", "text": shortcut}, {"role": "tutor", "text": first["reply"]}]).json()
    finally:
        llm.set_provider(None)
    assert provider.calls == []  # atalho não passa pelo LLM
    assert first["generated_by"] == "padrao" and first["fallback"] is False
    assert AI_NOTICE not in first["reply"]
    assert again["reply"] != first["reply"]  # repetir o atalho não devolve o mesmo texto


def test_tutor_free_questions_go_to_llm_with_ai_notice(api, db_session, rafa):
    attempt = _wrong_answer(api, db_session, rafa)
    provider = RecordingProvider()
    llm.set_provider(provider)
    try:
        first = _ask(api, rafa, attempt["question"].id, "Por que eu errei?").json()
        follow = _ask(api, rafa, attempt["question"].id, "Não entendi, explica de outro jeito",
                      [{"role": "aluno", "text": "Por que eu errei?"}, {"role": "tutor", "text": first["reply"]}]).json()
    finally:
        llm.set_provider(None)
    assert first["generated_by"] == follow["generated_by"] == "llm:gravador"
    assert first["reply"].endswith(AI_NOTICE) and follow["reply"].endswith(AI_NOTICE)
    # o aviso é do app, não do modelo: não volta para o LLM no histórico
    history, message = provider.calls[1]
    assert message == "Não entendi, explica de outro jeito"
    assert all(AI_NOTICE not in t.text for t in history)
