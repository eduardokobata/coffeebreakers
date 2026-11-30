"""Adaptador do Gemini com um transporte HTTP falso (sem rede e sem custo)."""

import json

import httpx
import pytest

from app import llm
from app.config import get_settings
from app.llm.base import LLMUnavailable, NodeContext, TutorContext
from app.llm.gemini_provider import COOLDOWN_SECONDS, DEFAULT_MODEL, GeminiProvider
from app.llm.mock import MockProvider
from app.llm.prompts import QUESTIONS_SCHEMA

NODE = NodeContext("EF06MA07", "Comparar frações", "desc", "matematica", ("fração", "denominador"), "texto aprovado",
                   None, 6)


def ok(text: str, finish: str = "STOP") -> dict:
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": finish}]}


class Server:
    """Responde em ordem; cada item é (status, json) ou uma exceção do httpx."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        status, body = r
        return httpx.Response(status, json=body)

    def body(self, i: int = 0) -> dict:
        return json.loads(self.requests[i].content)


def provider(*responses, **kw):
    server = Server(*responses)
    p = GeminiProvider("chave-de-teste", client=httpx.Client(transport=httpx.MockTransport(server)), **kw)
    return p, server


def test_request_shape_key_in_header_and_system_instruction():
    p, server = provider((200, ok("Uma fração tem numerador e denominador.")))
    assert p.generate_explanation(NODE, "curta").startswith("Uma fração")
    req = server.requests[0]
    assert req.url.path.endswith(f"/models/{DEFAULT_MODEL}:generateContent")
    assert req.headers["x-goog-api-key"] == "chave-de-teste"
    assert "key=" not in str(req.url)  # a chave nunca vai na URL (logs, proxies)
    body = server.body()
    assert "Matemática" in body["systemInstruction"]["parts"][0]["text"]
    assert "texto aprovado" in body["contents"][0]["parts"][0]["text"]
    assert "responseJsonSchema" not in body["generationConfig"]
    assert p.last_model == DEFAULT_MODEL


def test_question_generation_uses_json_schema_and_parses_drafts():
    data = {"questions": [
        {"stem": "Qual fração é maior: 2/3 ou 3/5?", "kind": "multipla_escolha", "options": ["2/3", "3/5", "iguais"],
         "answer": "2/3", "solution": "10/15 > 9/15. Resposta: 2/3", "difficulty": 3},
        {"stem": "Quanto é 1/4 + 2/4?", "kind": "numerica", "options": ["ignorado"], "answer": "3/4",
         "solution": "1/4 + 2/4 = 3/4. Resposta: 3/4", "difficulty": 2},
        {"stem": "malformada", "kind": "numerica"},  # sem campos obrigatórios: descartada
    ]}
    p, server = provider((200, ok(json.dumps(data))))
    drafts = p.generate_questions(NODE, 3, None, ["Exemplo existente"])
    assert [(d.kind, d.options, d.answer) for d in drafts] == [
        ("multipla_escolha", ("2/3", "3/5", "iguais"), "2/3"), ("numerica", None, "3/4")]
    config = server.body()["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert config["responseJsonSchema"] == QUESTIONS_SCHEMA
    prompt = server.body()["contents"][0]["parts"][0]["text"]
    assert "Exemplo existente" in prompt and "Escreva 3 questão(ões)" in prompt


def test_overloaded_or_slow_model_falls_back_to_next():
    p, server = provider((503, {"error": {"code": 503}}),
                         httpx.ReadTimeout("lento"),
                         (200, ok("ok")),
                         fallback_models=("reserva-1", "reserva-2"))
    assert p.write_report({}, "aluno", "ref") == "ok"
    paths = [r.url.path for r in server.requests]
    assert [x.split("/models/")[1] for x in paths] == [
        f"{DEFAULT_MODEL}:generateContent", "reserva-1:generateContent", "reserva-2:generateContent"]
    assert p.last_model == "reserva-2"


def test_all_models_unavailable_becomes_unavailable():
    p, _ = provider((429, {}), (503, {}), fallback_models=("reserva",))
    with pytest.raises(LLMUnavailable, match="indisponível"):
        p.write_report({}, "aluno", "ref")


def test_client_errors_do_not_retry():
    p, server = provider((403, {"error": {"message": "chave inválida"}}), fallback_models=("reserva",))
    with pytest.raises(LLMUnavailable, match="403"):
        p.generate_explanation(NODE, "curta")
    assert len(server.requests) == 1


@pytest.mark.parametrize("body", [
    {"promptFeedback": {"blockReason": "SAFETY"}},
    ok("", "SAFETY"),
    ok("cortado", "MAX_TOKENS"),
    {"candidates": []},
    ok("   "),
])
def test_refusal_truncation_and_empty_become_unavailable(body):
    p, _ = provider((200, body))
    with pytest.raises(LLMUnavailable):
        p.generate_explanation(NODE, "curta")


def test_thought_parts_are_ignored_and_invalid_json_is_unavailable():
    body = {"candidates": [{"finishReason": "STOP", "content": {"parts": [
        {"text": "pensando...", "thought": True}, {"text": "resposta final"}]}}]}
    p, _ = provider((200, body))
    assert p.generate_explanation(NODE, "curta") == "resposta final"
    p, _ = provider((200, ok("não é json")))
    with pytest.raises(LLMUnavailable, match="JSON"):
        p.structure_homework("texto")


def test_network_error_is_unavailable():
    p, _ = provider(httpx.ConnectError("sem rede"))
    with pytest.raises(LLMUnavailable, match="conexão"):
        p.write_report({}, "aluno", "ref")


def test_vision_ocr_sends_inline_data():
    p, server = provider((200, ok("1. Questão lida")))
    assert p.transcribe("folha.pdf", b"%PDF") == "1. Questão lida"
    part = server.body()["contents"][0]["parts"][0]
    assert part["inlineData"]["mimeType"] == "application/pdf"
    with pytest.raises(LLMUnavailable):
        p.transcribe("folha.docx", b"x")


def test_factory_selects_gemini_only_with_a_key(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "llm_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    monkeypatch.setattr(settings, "llm_model", "")
    monkeypatch.setattr(settings, "gemini_fallback_models", "a, b,,")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    llm.set_provider(None)
    try:
        assert isinstance(llm.get_provider(), MockProvider)
        monkeypatch.setattr(settings, "gemini_api_key", "chave")
        llm.set_provider(None)
        p = llm.get_provider()
        assert isinstance(p, GeminiProvider) and p.models == (DEFAULT_MODEL, "a", "b")
    finally:
        llm.set_provider(None)


TUTOR_CTX = TutorContext(NODE, "Quem comeu mais: 3/8 ou 1/3?", ("3/8", "1/3"), "3/8", "3/8 = 9/24 e 1/3 = 8/24.", "1/3")


def test_tutor_uses_short_timeout_and_low_thinking_on_gemini_3():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.path, request.extensions["timeout"]["read"], json.loads(request.content)))
        return httpx.Response(200, json=ok("Vamos ver: 3 × 3 = 9."))

    p = GeminiProvider("k", model="gemini-3.8-flash", fallback_models=(), timeout=40, tutor_timeout=7,
                       client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert p.tutor_reply(TUTOR_CTX, [], "Por que eu errei?") == "Vamos ver: 3 × 3 = 9."
    _, timeout, body = seen[0]
    assert timeout == 7
    assert body["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "low"}
    p.write_report({}, "aluno", "ref")  # o resto continua com o tempo longo e sem limitar o raciocínio
    assert seen[1][1] == 40 and "thinkingConfig" not in seen[1][2]["generationConfig"]


def test_thinking_level_is_not_sent_to_older_models():
    p, server = provider((200, ok("ok")), model="gemini-2.5-flash", fallback_models=())
    p.tutor_reply(TUTOR_CTX, [], "Por que eu errei?")
    assert "thinkingConfig" not in server.body()["generationConfig"]


def test_failing_model_is_benched_so_next_calls_skip_the_wait():
    now = [0.0]
    p, server = provider((503, {}), (200, ok("um")), (200, ok("dois")), (200, ok("tres")), (200, ok("quatro")),
                         fallback_models=("reserva",), clock=lambda: now[0])
    names = lambda: [r.url.path.split("/models/")[1].split(":")[0] for r in server.requests]
    assert p.write_report({}, "aluno", "ref") == "um"
    assert p.write_report({}, "aluno", "ref") == "dois"  # vai direto para a reserva
    assert names() == [DEFAULT_MODEL, "reserva", "reserva"]
    now[0] = COOLDOWN_SECONDS + 1  # passou o castigo: o principal volta para a frente da fila
    assert p.write_report({}, "aluno", "ref") == "tres"
    assert names()[-1] == DEFAULT_MODEL
