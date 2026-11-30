"""Provedor real Google Gemini (API REST do Google AI Studio). Ativado com LLM_PROVIDER=gemini.

Usa httpx direto (já é dependência) em vez de um SDK a mais. As mesmas regras do
provedor Anthropic valem aqui: nada do que o modelo escreve chega ao aluno sem
verificação, e qualquer falha vira LLMUnavailable para o chamador usar a
alternativa segura.

Disponibilidade: modelos "flash" podem responder 503/429 ou demorar em horários
de pico. Cada chamada tenta o modelo principal e, se ele estiver indisponível ou
estourar o tempo, os modelos de reserva (GEMINI_FALLBACK_MODELS), em ordem.
Um modelo que falhou assim fica de castigo por COOLDOWN_SECONDS: as chamadas
seguintes vão direto para o próximo da lista, em vez de esperar o mesmo erro
(ou o mesmo tempo esgotado) de novo.

O tira-dúvidas é conversa ao vivo com uma criança: usa um tempo limite curto
por modelo (TUTOR_TIMEOUT_SECONDS) e pouco raciocínio interno ("thinking"),
para responder em poucos segundos.
"""

import base64
import json
import logging
import time
from typing import Any

import httpx

from app.llm import prompts
from app.llm.base import DraftItem, LinkProposal, LLMUnavailable, NodeContext, QuestionDraft, TutorContext, TutorTurn
from app.llm.prompts import (
    EXPLANATION_SYSTEM,
    HOMEWORK_SCHEMA,
    IMAGE_TYPES,
    LINKS_SCHEMA,
    QUESTION_SYSTEM,
    QUESTIONS_SCHEMA,
    REPORT_SYSTEM,
)

log = logging.getLogger("app.llm")

BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODEL = "gemini-3.8-flash"
DEFAULT_FALLBACKS = ("gemini-3.5-flash", "gemini-3.5-flash-lite")
DEFAULT_TIMEOUT = 40.0
MAX_OUTPUT_TOKENS = 16000
# Sobrecarga/limite/falha do servidor: tenta o próximo modelo da lista.
RETRYABLE = {408, 429, 500, 502, 503, 504}
# Modelo sobrecarregado ou lento é pulado por este tempo (volta para o fim da fila, não some dela).
COOLDOWN_SECONDS = 120.0
DEFAULT_TUTOR_TIMEOUT = 12.0
# Raciocínio interno curto no tira-dúvidas: a resposta é curta e o tempo importa mais.
TUTOR_THINKING_LEVEL = "low"
BLOCKED = {"SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "IMAGE_SAFETY"}


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str | None = None, fallback_models: tuple[str, ...] = DEFAULT_FALLBACKS,
                 timeout: float = DEFAULT_TIMEOUT, client: httpx.Client | None = None, base_url: str = BASE_URL,
                 tutor_timeout: float = DEFAULT_TUTOR_TIMEOUT, clock=time.monotonic):
        if not api_key:
            raise ValueError("GEMINI_API_KEY ausente")
        self.api_key = api_key
        self.model = model or DEFAULT_MODEL
        self.models = tuple(dict.fromkeys([self.model, *fallback_models]))  # sem repetir, na ordem
        self.timeout = timeout
        self.tutor_timeout = tutor_timeout
        self.clock = clock
        self._cooldown: dict[str, float] = {}  # modelo -> até quando fica no fim da fila
        self.base_url = base_url.rstrip("/")
        self.client = client or httpx.Client(timeout=timeout)
        self.last_model: str | None = None  # modelo que respondeu a última chamada (vai para "gerado por")

    # --- chamada base --------------------------------------------------------------

    def _body(self, system: str, parts: list[dict], schema: dict | None, thinking: str | None = None) -> dict:
        config: dict[str, Any] = {"maxOutputTokens": MAX_OUTPUT_TOKENS}
        if thinking:
            config["thinkingConfig"] = {"thinkingLevel": thinking}
        if schema:
            config["responseMimeType"] = "application/json"
            config["responseJsonSchema"] = schema
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": config,
        }

    @staticmethod
    def _text(data: dict) -> str:
        feedback = data.get("promptFeedback") or {}
        if feedback.get("blockReason"):
            raise LLMUnavailable("o modelo recusou a solicitação")
        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMUnavailable("resposta vazia")
        cand = candidates[0]
        reason = cand.get("finishReason", "STOP")
        if reason in BLOCKED:
            raise LLMUnavailable("o modelo recusou a solicitação")
        if reason == "MAX_TOKENS":
            raise LLMUnavailable("resposta cortada pelo limite de tokens")
        parts = (cand.get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
        if not text:
            raise LLMUnavailable("resposta vazia")
        return text

    def _queue(self) -> list[str]:
        """Modelos na ordem configurada, com os que estão de castigo no fim (na ordem original)."""
        now = self.clock()
        ready = [m for m in self.models if self._cooldown.get(m, 0.0) <= now]
        return ready + [m for m in self.models if m not in ready]

    def _bench(self, model: str) -> None:
        self._cooldown[model] = self.clock() + COOLDOWN_SECONDS

    def _ask(self, system: str, parts: list[dict] | str, schema: dict | None = None,
             timeout: float | None = None, thinking: str | None = None) -> str:
        if isinstance(parts, str):
            parts = [{"text": parts}]
        timeout = timeout or self.timeout
        last_problem = "provedor indisponível"
        for model in self._queue():
            # thinkingLevel só existe na família 3; nos modelos antigos a API recusaria o pedido.
            body = self._body(system, parts, schema, thinking if model.startswith("gemini-3") else None)
            url = f"{self.base_url}/models/{model}:generateContent"
            try:
                res = self.client.post(url, json=body, timeout=timeout,
                                       headers={"x-goog-api-key": self.api_key})
            except httpx.TimeoutException:
                log.warning("Gemini %s: tempo esgotado (%ss); tentando o próximo modelo", model, timeout)
                self._bench(model)
                last_problem = "tempo de resposta esgotado"
                continue
            except httpx.HTTPError as exc:
                raise LLMUnavailable("sem conexão com o provedor") from exc
            if res.status_code in RETRYABLE:
                log.warning("Gemini %s respondeu %s; tentando o próximo modelo", model, res.status_code)
                self._bench(model)
                last_problem = ("limite de uso do provedor atingido" if res.status_code == 429
                                else f"provedor indisponível ({res.status_code})")
                continue
            if res.status_code >= 400:
                log.warning("Gemini %s respondeu %s: %s", model, res.status_code, res.text[:300])
                raise LLMUnavailable(f"erro do provedor ({res.status_code})")
            try:
                data = res.json()
            except ValueError as exc:
                raise LLMUnavailable("resposta inválida do provedor") from exc
            text = self._text(data)
            self._cooldown.pop(model, None)
            self.last_model = model
            return text
        raise LLMUnavailable(last_problem)

    def _ask_json(self, system: str, parts: list[dict] | str, schema: dict) -> dict:
        text = self._ask(system, parts, schema=schema)
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMUnavailable("JSON inválido do provedor") from exc
        if not isinstance(data, dict):
            raise LLMUnavailable("JSON inválido do provedor")
        return data

    # --- interface LLMProvider -------------------------------------------------------

    def generate_explanation(self, node: NodeContext, variant: str) -> str:
        return self._ask(EXPLANATION_SYSTEM, prompts.explanation_prompt(node, variant))

    def write_report(self, facts: dict, audience: str, reference: str) -> str:
        return self._ask(REPORT_SYSTEM, prompts.report_prompt(facts, audience, reference))

    def structure_homework(self, text: str) -> list[DraftItem]:
        return prompts.homework_items(self._ask_json(prompts.HOMEWORK_SYSTEM, text, HOMEWORK_SCHEMA))

    def propose_links(self, nodes: list[NodeContext], existing: set[tuple[str, str]]) -> list[LinkProposal]:
        data = self._ask_json(prompts.LINKS_SYSTEM, prompts.links_prompt(nodes, existing), LINKS_SCHEMA)
        return prompts.link_proposals(data, nodes)

    def generate_questions(self, node: NodeContext, count: int, difficulty: int | None,
                           examples: list[str]) -> list[QuestionDraft]:
        data = self._ask_json(QUESTION_SYSTEM, prompts.question_prompt(node, count, difficulty, examples),
                              QUESTIONS_SCHEMA)
        return prompts.parse_question_drafts(data)[:count]

    def tutor_reply(self, ctx: TutorContext, history: list[TutorTurn], message: str) -> str:
        return self._ask(prompts.TUTOR_SYSTEM, prompts.tutor_prompt(ctx, history, message),
                         timeout=self.tutor_timeout, thinking=TUTOR_THINKING_LEVEL)

    # --- OCR com visão -----------------------------------------------------------------

    def transcribe(self, filename: str, data: bytes) -> str:
        suffix = "." + filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        mime = IMAGE_TYPES.get(suffix) or ("application/pdf" if suffix == ".pdf" else None)
        if mime is None:
            raise LLMUnavailable("formato de arquivo não suportado pelo OCR")
        encoded = base64.standard_b64encode(data).decode("utf-8")
        parts = [{"inlineData": {"mimeType": mime, "data": encoded}}, {"text": prompts.OCR_INSTRUCTION}]
        return self._ask(prompts.OCR_SYSTEM, parts)
