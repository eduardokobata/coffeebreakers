"""Provedor determinístico, sem rede e sem custo: monta o texto a partir do conteúdo aprovado.

Serve para rodar a PoC localmente e nos testes. Passa pelas mesmas verificações
que um provedor real.
"""

import re
import unicodedata

from app.llm.base import DraftItem, LinkProposal, NodeContext, QuestionDraft, TutorContext, TutorTurn

_SENTENCE = re.compile(r"(?<=[.!?])\s+")
_QUESTION = re.compile(r"^\s*(\d{1,2})\s*[.)-]\s*(.+)$")
_OPTION = re.compile(r"^\s*([a-eA-E])\s*[).-]\s*(.+)$")
MAX_LINK_PROPOSALS = 6

# Rascunhos do mock: perguntas sobre os termos do corpus do nó, com distratores da outra disciplina.
_QUESTION_TEMPLATES = (
    "Qual destes termos está ligado à habilidade “{title}”?",
    "Ao estudar “{title}”, qual destas palavras-chave você vai usar?",
    "Qual termo abaixo faz parte do vocabulário de “{title}”?",
)
_DISTRACTORS = {
    "matematica": ("metáfora", "sujeito oculto", "parágrafo", "rima", "narrador"),
    "lingua_portuguesa": ("denominador", "equação", "ângulo reto", "porcentagem", "perímetro"),
}


def _first_sentences(text: str, n: int) -> str:
    return " ".join(_SENTENCE.split(text.strip())[:n])


def guided_reply(ctx: TutorContext, history: list[TutorTurn], message: str) -> str:
    """Tira-dúvidas sem LLM: explica o erro só com a questão, a resolução e o conteúdo aprovados.

    Serve de provedor local e de alternativa segura quando o LLM falha ou não passa na conferência.
    """
    turn = sum(1 for t in history if t.role == "tutor")
    node = ctx.node
    why = ctx.solution or _first_sentences(node.approved_text, 2)
    asked_example = "exemplo" in message.lower()
    if asked_example and node.example:
        return f"Claro! Veja este exemplo resolvido: {node.example} Agora compare com a questão: o caminho é parecido."
    if turn == 0:
        yours = f"Você respondeu “{ctx.student_response}”, mas" if ctx.student_response else "Aqui"
        return (
            f"Tudo bem errar, é assim que a gente aprende! {yours} a resposta esperada é “{ctx.expected}”. "
            f"Veja o porquê: {why} Em qual passo você pensou diferente?"
        )
    if turn == 1:
        tip = f" Um exemplo: {node.example}" if node.example else ""
        return (
            f"Vamos olhar a ideia principal de “{node.title}”: {_first_sentences(node.approved_text, 2)}{tip} "
            f"Releia a questão com essa ideia e veja por que “{ctx.expected}” funciona."
        )
    return (
        f"Boa pergunta! O caminho desta questão é este: {why} "
        "Se ainda ficou confuso, leve essa dúvida para o professor: ele pode explicar de outro jeito."
    )


def canned_reply(ctx: TutorContext, history: list[TutorTurn], intent: str) -> str:
    """Resposta fixa para os atalhos do chat ("Explica de outro jeito", "Me dá um exemplo").

    Determinística de propósito: só usa o conteúdo aprovado. Se o aluno repete o atalho,
    a resposta muda para não devolver o mesmo texto.
    """
    node = ctx.node
    idea = _first_sentences(node.approved_text, 2)
    why = ctx.solution or idea
    asked_before = sum(1 for t in history if t.role == "aluno" and canned_intent(t.text) == intent)
    if intent == "exemplo":
        if node.example and asked_before == 0:
            return f"Claro! Veja este exemplo resolvido: {node.example} Agora compare com a questão: o caminho é parecido."
        return (
            f"Vamos usar a própria questão como exemplo. A resposta é “{ctx.expected}”, e o caminho é este: {why} "
            "Tente inventar uma questão parecida, trocando os números ou as palavras, e resolva do mesmo jeito."
        )
    options = [
        f"Vamos olhar a ideia principal de “{node.title}”: {idea} "
        f"Releia a questão com essa ideia e veja por que “{ctx.expected}” funciona.",
        f"Pense assim, passo a passo: {why} Seguindo esse caminho, a resposta fica “{ctx.expected}”.",
        f"Uma última forma de ver: em “{node.title}”, o mais importante é isto: {idea} "
        "Se ainda ficou confuso, leve essa dúvida para o professor: ele pode explicar de outro jeito.",
    ]
    return options[min(asked_before, len(options) - 1)]


_CANNED = {"explica de outro jeito": "outro_jeito", "me da um exemplo": "exemplo"}


def canned_intent(message: str) -> str | None:
    """Reconhece os atalhos do chat (texto exato do botão, sem ligar para acento/pontuação)."""
    plain = unicodedata.normalize("NFKD", message.lower())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    plain = " ".join(re.sub(r"[^\w\s]", " ", plain).split())
    return _CANNED.get(plain)


class MockProvider:
    name = "mock"

    def tutor_reply(self, ctx: TutorContext, history: list[TutorTurn], message: str) -> str:
        return guided_reply(ctx, history, message)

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

    def generate_questions(self, node: NodeContext, count: int, difficulty: int | None,
                           examples: list[str]) -> list[QuestionDraft]:
        """Determinístico: varia modelo de enunciado e termo correto a partir do que já existe no banco."""
        terms = [t for t in dict.fromkeys(node.terms) if t]
        if not terms:
            return []
        pool = [d for d in _DISTRACTORS.get(node.discipline, _DISTRACTORS["matematica"]) if d not in terms]
        offset = len(examples)
        out = []
        for i in range(count):
            k = offset + i
            correct = terms[k % len(terms)]
            distractors = [pool[(k + j) % len(pool)] for j in range(3)]
            options = distractors[:]
            options.insert(k % 4, correct)
            out.append(QuestionDraft(
                stem=_QUESTION_TEMPLATES[k % len(_QUESTION_TEMPLATES)].format(title=node.title),
                kind="multipla_escolha", options=tuple(options), answer=correct,
                solution=f"“{correct}” é um dos termos do texto aprovado de “{node.title}”. Resposta: {correct}",
                difficulty=difficulty or 2,
            ))
        return out
