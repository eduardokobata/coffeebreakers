"""Adaptador do provedor real com um cliente falso (sem rede e sem custo)."""

import json
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from app import llm
from app.config import get_settings
from app.llm.anthropic_provider import DEFAULT_MODEL, FALLBACK_BETA, AnthropicProvider
from app.llm.base import LLMUnavailable, NodeContext
from app.llm.mock import MockProvider


def reply(text: str, stop: str = "end_turn"):
    return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=text)])


class FakeMessages:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def provider(*responses):
    messages = FakeMessages(*responses)
    return AnthropicProvider(client=SimpleNamespace(beta=SimpleNamespace(messages=messages))), messages


NODE = NodeContext("EF06MA07", "Comparar frações", "desc", "matematica", ("fração", "denominador"), "texto aprovado", None, 6)


def test_request_shape_uses_default_model_and_server_side_fallback():
    p, calls = provider(reply("Uma fração tem numerador e denominador."))
    assert p.generate_explanation(NODE, "curta").startswith("Uma fração")
    call = calls.calls[0]
    assert call["model"] == DEFAULT_MODEL == "claude-opus-5-5"
    assert call["betas"] == [FALLBACK_BETA] and call["fallbacks"] == "default"
    assert call["output_config"]["effort"] == "medium"
    assert "thinking" not in call and "temperature" not in call
    assert "texto aprovado" in call["messages"][0]["content"]


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_refusal_and_truncation_become_unavailable(stop):
    p, _ = provider(reply("", stop))
    with pytest.raises(LLMUnavailable):
        p.generate_explanation(NODE, "curta")


def test_network_and_rate_limit_errors_become_unavailable():
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    p, _ = provider(anthropic.APIConnectionError(request=request))
    with pytest.raises(LLMUnavailable, match="conexão"):
        p.write_report({}, "aluno", "ref")
    limited = anthropic.RateLimitError("limite", response=httpx.Response(429, request=request), body=None)
    p, _ = provider(limited)
    with pytest.raises(LLMUnavailable, match="limite"):
        p.write_report({}, "aluno", "ref")


def test_homework_structuring_never_carries_answers():
    data = {"items": [{"stem": "Quanto é 2 + 2?", "kind": "numerica", "options": []},
                      {"stem": "Qual é maior?", "kind": "multipla_escolha", "options": ["1/2", "1/3"]}]}
    p, calls = provider(reply(json.dumps(data)))
    items = p.structure_homework("1. Quanto é 2 + 2? ...")
    assert [(i.kind, i.options) for i in items] == [("numerica", None), ("multipla_escolha", ("1/2", "1/3"))]
    schema = calls.calls[0]["output_config"]["format"]["schema"]
    assert "answer" not in json.dumps(schema)


def test_invalid_json_is_unavailable():
    p, _ = provider(reply("não é json"))
    with pytest.raises(LLMUnavailable):
        p.structure_homework("texto")


def test_link_proposals_drop_unknown_nodes():
    data = {"proposals": [{"prerequisite": "EF06MA07", "dependent": "EF99XX99", "rationale": "x"},
                          {"prerequisite": "EF06MA07", "dependent": "EF06MA10", "rationale": "base"}]}
    p, _ = provider(reply(json.dumps(data)))
    other = NodeContext("EF06MA10", "Somar frações", "", "matematica", (), "", None, 6)
    out = p.propose_links([NODE, other], set())
    assert [(x.prerequisite, x.dependent) for x in out] == [("EF06MA07", "EF06MA10")]


def test_vision_ocr_builds_image_block():
    p, calls = provider(reply("1. Questão lida"))
    assert p.transcribe("folha.png", b"\x89PNG") == "1. Questão lida"
    block = calls.calls[0]["messages"][0]["content"][0]
    assert block["type"] == "image" and block["source"]["media_type"] == "image/png"
    with pytest.raises(LLMUnavailable):
        p.transcribe("folha.docx", b"x")


def test_factory_falls_back_to_mock_without_credentials(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "llm_provider", "anthropic")
    monkeypatch.setattr(settings, "anthropic_api_key", "")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    llm.set_provider(None)
    try:
        assert isinstance(llm.get_provider(), MockProvider)
        monkeypatch.setattr(settings, "anthropic_api_key", "sk-test")
        llm.set_provider(None)
        assert isinstance(llm.get_provider(), AnthropicProvider)
    finally:
        llm.set_provider(None)


def test_question_generation_uses_structured_output():
    data = {"questions": [{"stem": "Quanto é 1/4 + 2/4?", "kind": "numerica", "options": [], "answer": "3/4",
                           "solution": "1/4 + 2/4 = 3/4. Resposta: 3/4", "difficulty": 2}]}
    p, calls = provider(reply(json.dumps(data)))
    drafts = p.generate_questions(NODE, 1, 2, [])
    assert [(d.kind, d.answer, d.difficulty) for d in drafts] == [("numerica", "3/4", 2)]
    call = calls.calls[0]
    assert call["output_config"]["format"]["schema"]["required"] == ["questions"]
    assert "nível 2" in call["messages"][0]["content"]
