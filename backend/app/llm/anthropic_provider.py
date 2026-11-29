"""Provedor real (Claude, via SDK oficial da Anthropic). Ativado com LLM_PROVIDER=anthropic.

Mesmo com o provedor real, nada do que ele escreve chega ao aluno sem verificação:
explicações passam pela checagem de contas e ancoragem, relatórios pelo validador
factual, rascunhos de tarefa pela confirmação do professor e propostas de vínculo
pela revisão de educadores. Qualquer falha (rede, limite, recusa) vira
LLMUnavailable e o chamador usa a alternativa segura.
"""

import base64
import json
import logging
from typing import Any

import anthropic

from app.llm.base import DraftItem, LinkProposal, LLMUnavailable, NodeContext

log = logging.getLogger("app.llm")

DEFAULT_MODEL = "claude-opus-5-5"
MAX_TOKENS = 16000
# Recusas são roteadas pelo servidor para o modelo de reserva recomendado.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

EXPLANATION_SYSTEM = (
    "Você escreve explicações de Matemática e Língua Portuguesa para alunos do Ensino Fundamental II (11 a 14 anos), "
    "em português do Brasil, num tom acolhedor e direto. Use apenas o conteúdo de referência aprovado que você recebe: "
    "não traga fatos, regras ou exemplos que não estejam nele. Se escrever contas, use o formato 'a + b = c' com "
    "resultados corretos. Responda só com o texto da explicação, sem título nem markdown."
)
VARIANT_SPEC = {
    "curta": "Variante CURTA: 1 ou 2 frases com a ideia principal.",
    "padrao": "Variante PADRÃO: um parágrafo curto.",
    "aprofundada": "Variante APROFUNDADA: dois parágrafos curtos, com um exemplo passo a passo tirado da referência.",
}

REPORT_SYSTEM = (
    "Você redige relatórios de progresso escolar a partir de fatos em JSON, em português do Brasil. Regras: "
    "(1) use SOMENTE os fatos recebidos; não invente afirmações, causas ou recomendações que eles não sustentem; "
    "(2) todo número precisa aparecer exatamente nos fatos e deve ser escrito com algarismos; "
    "(3) só cite códigos BNCC (ex.: EF06MA07) no relatório do professor; "
    "(4) fale de lacunas com calma, sem palavras alarmantes ou que culpem a criança; "
    "(5) responda só com o texto, sem títulos nem markdown."
)
AUDIENCE_STYLE = {
    "aluno": "Público: o próprio aluno. Texto curto (até 4 frases), gentil e motivador, falando com 'você'.",
    "responsavel": "Público: pai, mãe ou responsável. Uma história curta em linguagem simples, sem jargão pedagógico.",
    "professor": "Público: professor. Resumo objetivo de domínio por capítulo, lacunas (com código BNCC) e conclusão.",
}

HOMEWORK_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "stem": {"type": "string"},
                    "kind": {"type": "string", "enum": ["multipla_escolha", "numerica"]},
                    "options": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["stem", "kind", "options"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}

LINKS_SCHEMA = {
    "type": "object",
    "properties": {
        "proposals": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "prerequisite": {"type": "string"},
                    "dependent": {"type": "string"},
                    "rationale": {"type": "string"},
                },
                "required": ["prerequisite", "dependent", "rationale"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["proposals"],
    "additionalProperties": False,
}

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}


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
        prompt = (
            f"Habilidade {node.node_id}: {node.title}\n"
            f"Descrição: {node.description}\n"
            f"Texto aprovado (referência): {node.approved_text}\n"
            f"Exemplo resolvido aprovado: {node.example or '(não há)'}\n"
            f"Use pelo menos dois destes termos: {', '.join(node.terms)}\n"
            f"{VARIANT_SPEC.get(variant, VARIANT_SPEC['padrao'])}"
        )
        return self._ask(EXPLANATION_SYSTEM, prompt, effort="medium")

    def write_report(self, facts: dict, audience: str, reference: str) -> str:
        prompt = (
            f"{AUDIENCE_STYLE[audience]}\n\n"
            f"Fatos (JSON):\n{json.dumps(facts, ensure_ascii=False, default=str)}\n\n"
            f"Texto de referência gerado por código a partir dos mesmos fatos (pode reescrever com mais clareza, "
            f"sem acrescentar informação):\n{reference}"
        )
        return self._ask(REPORT_SYSTEM, prompt, effort="medium")

    def structure_homework(self, text: str) -> list[DraftItem]:
        system = (
            "Você separa o texto de uma folha de exercícios (lido por OCR) em questões. Copie enunciados e "
            "alternativas fielmente, corrigindo só falhas óbvias de OCR. NUNCA indique a resposta certa nem "
            "gabarito: quem informa o gabarito é o professor. Questões sem alternativas são 'numerica' com options vazio."
        )
        data = self._ask_json(system, text, HOMEWORK_SCHEMA)
        return [
            DraftItem(i["stem"].strip(), i["kind"], tuple(i["options"]) if i["kind"] == "multipla_escolha" and i["options"] else None)
            for i in data.get("items", [])
            if i.get("stem", "").strip()
        ]

    def propose_links(self, nodes: list[NodeContext], existing: set[tuple[str, str]]) -> list[LinkProposal]:
        system = (
            "Você é um especialista em currículo (BNCC) e propõe vínculos de pré-requisito entre habilidades da MESMA "
            "disciplina, para revisão de educadores. Proponha no máximo 6, só os mais claros, com justificativa curta."
        )
        catalog = "\n".join(f"{n.node_id} | {n.discipline} | {n.grade}º ano | {n.title}" for n in nodes)
        known = "\n".join(f"{a} -> {b}" for a, b in sorted(existing))
        data = self._ask_json(system, f"Habilidades:\n{catalog}\n\nVínculos já existentes:\n{known}", LINKS_SCHEMA)
        ids = {n.node_id for n in nodes}
        return [
            LinkProposal(p["prerequisite"], p["dependent"], p["rationale"])
            for p in data.get("proposals", [])
            if p["prerequisite"] in ids and p["dependent"] in ids
        ]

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
        instruction = {"type": "text", "text": "Transcreva fielmente todo o texto desta folha de exercícios, linha a linha."}
        return self._ask("Você transcreve documentos escolares sem resumir nem corrigir o conteúdo.",
                         [block, instruction], effort="low")
