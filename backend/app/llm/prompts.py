"""Textos de instrução e schemas compartilhados pelos provedores reais (Anthropic e Gemini).

Os dois provedores pedem a mesma coisa, com as mesmas regras; só muda o formato da chamada.
"""

import json

from app.llm.base import DraftItem, LinkProposal, NodeContext, QuestionDraft, TutorContext, TutorTurn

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

QUESTION_SYSTEM = (
    "Você é autor de itens de avaliação (estilo SAEB/OBMEP) para o Ensino Fundamental II no Brasil e escreve "
    "RASCUNHOS de questões para a curadoria revisar, em português do Brasil. Regras: "
    "(1) cada questão avalia só a habilidade BNCC indicada, no nível do ano informado; "
    "(2) use apenas o conteúdo de referência recebido, sem fatos externos ou dados que precisem de pesquisa; "
    "(3) nunca copie questões de provas reais nem os exemplos recebidos; "
    "(4) múltipla escolha tem de 3 a 5 alternativas curtas e distintas, com exatamente uma correta, e 'answer' "
    "repete o texto exato da alternativa correta; distratores refletem erros comuns de alunos; "
    "(5) questão 'numerica' tem options vazio e 'answer' só com o número (inteiro, decimal com vírgula ou fração a/b); "
    "(6) 'solution' é a resolução comentada, curta, que termina com 'Resposta: <gabarito>'; contas no formato "
    "'a + b = c' com resultados corretos; "
    "(7) 'difficulty' de 1 (muito fácil) a 5 (desafio); "
    "(8) linguagem respeitosa, sem estereótipos, sem marcas, sem dados pessoais."
)

QUESTIONS_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "stem": {"type": "string"},
                    "kind": {"type": "string", "enum": ["multipla_escolha", "numerica"]},
                    "options": {"type": "array", "items": {"type": "string"}},
                    "answer": {"type": "string"},
                    "solution": {"type": "string"},
                    "difficulty": {"type": "integer"},
                },
                "required": ["stem", "kind", "options", "answer", "solution", "difficulty"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}


def question_prompt(node: NodeContext, count: int, difficulty: int | None, examples: list[str]) -> str:
    level = f"Todas no nível {difficulty}." if difficulty else "Varie os níveis entre 2 e 4."
    shown = "\n".join(f"- {e}" for e in examples[:5]) or "(nenhuma)"
    return (
        f"Habilidade {node.node_id} ({node.grade}º ano, {node.discipline}): {node.title}\n"
        f"Descrição: {node.description}\n"
        f"Texto aprovado (referência): {node.approved_text}\n"
        f"Exemplo resolvido aprovado: {node.example or '(não há)'}\n"
        f"Termos do corpus autorizado: {', '.join(node.terms) or '(não há)'}\n"
        f"Questões que já existem no banco (não repita nem parafraseie):\n{shown}\n\n"
        f"Escreva {count} questão(ões) nova(s). {level}"
    )


def parse_question_drafts(data: dict) -> list[QuestionDraft]:
    """JSON do provedor -> rascunhos; itens malformados são descartados (a verificação vem depois)."""
    out = []
    for q in data.get("questions", []):
        try:
            kind = str(q["kind"])
            options = tuple(str(o) for o in q.get("options") or ()) or None
            out.append(QuestionDraft(
                stem=str(q["stem"]).strip(), kind=kind,
                options=options if kind == "multipla_escolha" else None,
                answer=str(q["answer"]).strip(), solution=str(q.get("solution") or "").strip(),
                difficulty=int(q["difficulty"]),
            ))
        except (KeyError, TypeError, ValueError):
            continue
    return out


# --- demais tarefas -------------------------------------------------------------------

HOMEWORK_SYSTEM = (
    "Você separa o texto de uma folha de exercícios (lido por OCR) em questões. Copie enunciados e "
    "alternativas fielmente, corrigindo só falhas óbvias de OCR. NUNCA indique a resposta certa nem "
    "gabarito: quem informa o gabarito é o professor. Questões sem alternativas são 'numerica' com options vazio."
)
LINKS_SYSTEM = (
    "Você é um especialista em currículo (BNCC) e propõe vínculos de pré-requisito entre habilidades da MESMA "
    "disciplina, para revisão de educadores. Proponha no máximo 6, só os mais claros, com justificativa curta."
)
OCR_SYSTEM = "Você transcreve documentos escolares sem resumir nem corrigir o conteúdo."
OCR_INSTRUCTION = "Transcreva fielmente todo o texto desta folha de exercícios, linha a linha."


def explanation_prompt(node: NodeContext, variant: str) -> str:
    return (
        f"Habilidade {node.node_id}: {node.title}\n"
        f"Descrição: {node.description}\n"
        f"Texto aprovado (referência): {node.approved_text}\n"
        f"Exemplo resolvido aprovado: {node.example or '(não há)'}\n"
        f"Use pelo menos dois destes termos: {', '.join(node.terms)}\n"
        f"{VARIANT_SPEC.get(variant, VARIANT_SPEC['padrao'])}"
    )


def report_prompt(facts: dict, audience: str, reference: str) -> str:
    return (
        f"{AUDIENCE_STYLE[audience]}\n\n"
        f"Fatos (JSON):\n{json.dumps(facts, ensure_ascii=False, default=str)}\n\n"
        f"Texto de referência gerado por código a partir dos mesmos fatos (pode reescrever com mais clareza, "
        f"sem acrescentar informação):\n{reference}"
    )


def links_prompt(nodes: list[NodeContext], existing: set[tuple[str, str]]) -> str:
    catalog = "\n".join(f"{n.node_id} | {n.discipline} | {n.grade}º ano | {n.title}" for n in nodes)
    known = "\n".join(f"{a} -> {b}" for a, b in sorted(existing))
    return f"Habilidades:\n{catalog}\n\nVínculos já existentes:\n{known}"


def homework_items(data: dict) -> list[DraftItem]:
    return [
        DraftItem(i["stem"].strip(), i["kind"],
                  tuple(i["options"]) if i["kind"] == "multipla_escolha" and i["options"] else None)
        for i in data.get("items", [])
        if i.get("stem", "").strip()
    ]


def link_proposals(data: dict, nodes: list[NodeContext]) -> list[LinkProposal]:
    ids = {n.node_id for n in nodes}
    return [
        LinkProposal(p["prerequisite"], p["dependent"], p["rationale"])
        for p in data.get("proposals", [])
        if p["prerequisite"] in ids and p["dependent"] in ids
    ]


# --- tira-dúvidas pós-erro ------------------------------------------------------------

TUTOR_SYSTEM = (
    "Você é o Marco, professor particular de um app de estudo para crianças e adolescentes do Ensino "
    "Fundamental (6 a 14 anos), em português do Brasil. O aluno acabou de errar a questão descrita abaixo "
    "e quer entender o erro. Seu objetivo é que ele ENTENDA a ideia, não só saiba a resposta.\n"
    "Como ensinar:\n"
    "(1) Descubra o raciocínio por trás da resposta do aluno: que ideia levaria alguém a escolher aquilo? "
    "Na primeira resposta, diga essa ideia com gentileza ('Acho que você pensou que...') e mostre, com um "
    "caso concreto, por que ela não funciona aqui.\n"
    "(2) Responda exatamente à dúvida da nova mensagem. Se o aluno revelar um jeito de pensar, trabalhe "
    "em cima dele.\n"
    "(3) Se o aluno disser que não entendeu, NÃO repita a mesma explicação: mude o caminho (uma imagem do "
    "dia a dia, números menores, um passo de cada vez, comparar com algo que ele já sabe).\n"
    "(4) Mostre cada passo; nenhuma conta fica escondida: escreva toda conta no formato '8 × 3 = 24', "
    "sempre com resultado correto. Prefira números pequenos e situações concretas (pizza, dinheiro, "
    "figurinhas, régua).\n"
    "(5) Termine com UMA pergunta curta que o aluno consiga responder sozinho e que mostre se ele "
    "entendeu (por exemplo, um caso parecido e mais fácil). Não faça pergunta retórica ('faz sentido?', "
    "'não acha?').\n"
    "(6) Não comece toda mensagem com frase de consolo. Um encorajamento curto e específico na primeira "
    "resposta basta; depois, vá direto ao ponto.\n"
    "Limites:\n"
    "(7) Tom acolhedor e paciente, palavras do nível do ano escolar indicado; nunca culpe, compare ou "
    "ironize o aluno.\n"
    "(8) Use apenas a questão, a resolução aprovada e o conteúdo de referência recebidos; não invente "
    "regras, fatos ou fontes; se não souber, diga que é melhor perguntar ao professor.\n"
    "(9) Fale só desta questão e deste conteúdo; se o aluno puxar outro assunto, traga a conversa de "
    "volta com gentileza; nunca peça nem comente dados pessoais (nome completo, endereço, telefone, "
    "escola, fotos), não use links e não indique sites; se o aluno contar que está triste, com medo ou em "
    "perigo, responda com carinho e diga para falar com um adulto de confiança, como a família ou o "
    "professor.\n"
    "(10) No máximo 6 frases curtas (até 600 caracteres). Texto simples, uma ideia por linha, sem "
    "markdown, sem títulos, sem listas com símbolos e sem emojis."
)


def tutor_prompt(ctx: TutorContext, history: list[TutorTurn], message: str) -> str:
    node = ctx.node
    options = "\n".join(f"- {o}" for o in ctx.options) if ctx.options else "(questão de resposta numérica)"
    transcript = "\n".join(
        f"{'Aluno' if t.role == 'aluno' else 'Marco'}: {t.text}" for t in history
    ) or "(início da conversa)"
    return (
        f"Habilidade {node.node_id} ({node.grade}º ano, {node.discipline}): {node.title}\n"
        f"Conteúdo aprovado (referência): {node.approved_text}\n"
        f"Exemplo resolvido aprovado: {node.example or '(não há)'}\n\n"
        f"Questão: {ctx.stem}\n"
        f"Alternativas:\n{options}\n"
        f"Resposta do aluno: {ctx.student_response or '(não informada)'}\n"
        f"Resposta esperada: {ctx.expected}\n"
        f"Resolução aprovada: {ctx.solution or '(não há)'}\n\n"
        f"Conversa até agora:\n{transcript}\n\n"
        f"Nova mensagem do aluno: {message}\n\n"
        f"Responda como o Marco."
    )
