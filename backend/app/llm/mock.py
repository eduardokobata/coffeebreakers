"""Provedor determinístico, sem rede e sem custo: monta o texto a partir do conteúdo aprovado.

Serve para rodar a PoC localmente e nos testes. Passa pelas mesmas verificações
que um provedor real.
"""

import re
import unicodedata

from app.llm.base import DraftItem, LinkProposal, NodeContext

_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_QUESTION = re.compile(r"^\s*(\d{1,2})\s*[.)-]\s*(.+)$")
_OPTION = re.compile(r"^\s*([a-eA-E])\s*[).-]\s*(.+)$")
MAX_LINK_PROPOSALS = 6


class MockProvider:
    name = "mock"

    def generate_explanation(self, node: NodeContext, variant: str) -> str:
        sentences = _SENTENCE.split(node.approved_text.strip())
        keywords = ", ".join(node.terms[:3])
        if variant == "curta":
            return f"{sentences[0]} Palavras-chave: {keywords}."
        if variant == "aprofundada":
            parts = [node.approved_text]
            if node.example:
                parts.append(f"Vamos ver um exemplo passo a passo. {node.example}")
            parts.append(f"Dica: quando ficar em dúvida, volte a estas ideias: {keywords}.")
            return " ".join(parts)
        return node.approved_text

    def write_report(self, facts: dict, audience: str, reference: str) -> str:
        return reference  # o texto de referência já é montado só com os fatos

    def structure_homework(self, text: str) -> list[DraftItem]:
        items: list[dict] = []
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            q = _QUESTION.match(line)
            o = _OPTION.match(line)
            if q:
                items.append({"stem": q.group(2).strip(), "options": []})
            elif o and items:
                items[-1]["options"].append(o.group(2).strip())
            elif items and not items[-1]["options"]:
                items[-1]["stem"] += " " + line  # continuação do enunciado
        return [
            DraftItem(it["stem"], "multipla_escolha" if it["options"] else "numerica",
                      tuple(it["options"]) if it["options"] else None)
            for it in items
        ]

    def propose_links(self, nodes: list[NodeContext], existing: set[tuple[str, str]]) -> list[LinkProposal]:
        """Heurística determinística: mesmo conceito-chave, ano anterior, mesma disciplina."""
        def norm(t: str) -> str:
            return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")

        out: list[LinkProposal] = []
        for b in nodes:
            for a in nodes:
                if a.node_id == b.node_id or a.discipline != b.discipline or (a.node_id, b.node_id) in existing:
                    continue
                original = {norm(t): t for t in a.terms}
                shared = sorted(original[k] for k in set(original) & {norm(t) for t in b.terms})
                if shared and a.grade < b.grade:
                    out.append(LinkProposal(
                        a.node_id, b.node_id,
                        f"As duas habilidades usam {', '.join(shared)}; “{a.title}” costuma vir antes "
                        f"de “{b.title}”.",
                    ))
        out.sort(key=lambda p: (p.dependent, p.prerequisite))
        return out[:MAX_LINK_PROPOSALS]
