"""Provedor real (Claude, via SDK oficial da Anthropic). Ativado com LLM_PROVIDER=anthropic.

Mesmo com o provedor real, nada do que ele escreve chega ao aluno sem verificação:
explicações passam pela checagem de contas e ancoragem, relatórios pelo validador
factual, rascunhos de tarefa pela confirmação do professor, propostas de vínculo
pela revisão de educadores e questões geradas pela verificação por código e
pela aprovação de um educador. Qualquer falha (rede, limite, recusa) vira
LLMUnavailable e o chamador usa a alternativa segura.
"""

import base64
import json
import logging
from typing import Any

import anthropic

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

DEFAULT_MODEL = "claude-opus-5-5"
MAX_TOKENS = 16000
# Recusas são roteadas pelo servidor para o modelo de reserva recomendado.
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str | None = None, model: str | None = None, client: Any = None):
        # Sem api_key explícita, o SDK resolve as credenciais do ambiente (ANTHROPIC_API_KEY etc.).
        self.client = client or anthropic.Anthropic(api_key=api_key or None)
        self.model = model or DEFAULT_MODEL

    # --- chamada base --------------------------------------------------------------

    def _ask(self, system: str, content: Any, effort: str = "medium", schema: dict | None = None) -> str:
        output_config: dict = {"effort": effort}
        if schema:
            output_config["format"] = {"type": "json_schema", "schema": schema}
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=[{"role": "user", "content": content}],
                output_config=output_config,
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
        except anthropic.RateLimitError as exc:
            raise LLMUnavailable("limite de uso do provedor atingido") from exc
        except anthropic.APIStatusError as exc:
            log.warning("LLM respondeu %s (request id %s)", exc.status_code, getattr(exc, "request_id", None))
            raise LLMUnavailable(f"erro do provedor ({exc.status_code})") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMUnavailable("sem conexão com o provedor") from exc
        if response.stop_reason == "refusal":
            raise LLMUnavailable("o modelo recusou a solicitação")
        if response.stop_reason == "max_tokens":
            raise LLMUnavailable("resposta cortada pelo limite de tokens")
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        if not text:
            raise LLMUnavailable("resposta vazia")
        return text

    def _ask_json(self, system: str, content: Any, schema: dict, effort: str = "low") -> dict:
        text = self._ask(system, content, effort=effort, schema=schema)
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMUnavailable("JSON inválido do provedor") from exc

    # --- interface LLMProvider -------------------------------------------------------

    def generate_explanation(self, node: NodeContext, variant: str) -> str:
        return self._ask(EXPLANATION_SYSTEM, prompts.explanation_prompt(node, variant), effort="medium")

    def write_report(self, facts: dict, audience: str, reference: str) -> str:
        return self._ask(REPORT_SYSTEM, prompts.report_prompt(facts, audience, reference), effort="medium")

    def structure_homework(self, text: str) -> list[DraftItem]:
        return prompts.homework_items(self._ask_json(prompts.HOMEWORK_SYSTEM, text, HOMEWORK_SCHEMA))

    def propose_links(self, nodes: list[NodeContext], existing: set[tuple[str, str]]) -> list[LinkProposal]:
        data = self._ask_json(prompts.LINKS_SYSTEM, prompts.links_prompt(nodes, existing), LINKS_SCHEMA)
        return prompts.link_proposals(data, nodes)

    def generate_questions(self, node: NodeContext, count: int, difficulty: int | None,
                           examples: list[str]) -> list[QuestionDraft]:
        data = self._ask_json(QUESTION_SYSTEM, prompts.question_prompt(node, count, difficulty, examples),
                              QUESTIONS_SCHEMA, effort="medium")
        return prompts.parse_question_drafts(data)[:count]

    def tutor_reply(self, ctx: TutorContext, history: list[TutorTurn], message: str) -> str:
        return self._ask(prompts.TUTOR_SYSTEM, prompts.tutor_prompt(ctx, history, message), effort="low")

    # --- OCR com visão -----------------------------------------------------------------

    def transcribe(self, filename: str, data: bytes) -> str:
        suffix = "." + filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
        encoded = base64.standard_b64encode(data).decode("utf-8")
        if suffix in IMAGE_TYPES:
            block = {"type": "image", "source": {"type": "base64", "media_type": IMAGE_TYPES[suffix], "data": encoded}}
        elif suffix == ".pdf":
            block = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": encoded}}
        else:
            raise LLMUnavailable("formato de arquivo não suportado pelo OCR")
        instruction = {"type": "text", "text": prompts.OCR_INSTRUCTION}
        return self._ask(prompts.OCR_SYSTEM, [block, instruction], effort="low")
