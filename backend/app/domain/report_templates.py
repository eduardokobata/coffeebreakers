"""Textos determinísticos dos relatórios, por público.

São a referência de tom e o fallback seguro quando o texto do LLM não passa
no validador factual. Redação deliberadamente calma.
"""

from enum import Enum

from app.domain.report_facts import ReportFacts


class Audience(str, Enum):
    ALUNO = "aluno"
    RESPONSAVEL = "responsavel"
    PROFESSOR = "professor"


def _first_name(name: str) -> str:
    return name.split()[0] if name else name


def _when(days: int) -> str:
    return "hoje" if days == 0 else "ontem" if days == 1 else f"há {days} dias"


def render_student(f: ReportFacts) -> str:
    name = _first_name(f.student_name)
    lines = [f"Oi, {name}!"]
    if f.strongest:
        lines.append(f"Você está mandando bem em {f.strongest.title}: {f.strongest.mastery_pct}% de domínio.")
    if f.answers_recent:
        lines.append(f"Nos últimos {f.window_days} dias você respondeu {f.answers_recent} questões.")
    if f.gaps:
        lines.append(f"Vamos dar uma revisada rapidinha em {f.gaps[0].title}. Isso vai ajudar no que vem depois.")
    for t in f.trends:
        if t.direction == "subiu":
            lines.append(f"Seu domínio em {t.chapter_title} subiu {t.delta_pp} pontos. Continue assim!")
    if f.days_since_last_activity is not None and f.days_since_last_activity >= 2:
        lines.append(f"Faz {f.days_since_last_activity} dias desde a sua última atividade. Que tal uma missão curta hoje?")
    return " ".join(lines)


def render_guardian(f: ReportFacts) -> str:
    name = _first_name(f.student_name)
    parts = []
    if f.answers_recent:
        parts.append(
            f"Nos últimos {f.window_days} dias, {name} respondeu {f.answers_recent} questões "
            f"e acertou {f.correct_recent}."
        )
    else:
        parts.append(f"{name} não estudou no app nos últimos {f.window_days} dias.")
    if f.days_since_last_activity is not None:
        parts.append(f"A última atividade foi {_when(f.days_since_last_activity)}.")
    if f.strongest:
        parts.append(
            f"O ponto mais forte agora é {f.strongest.title}, com {f.strongest.mastery_pct}% de domínio."
        )
    by_origin: dict[str, list[str]] = {}
    for g in f.gaps:
        by_origin.setdefault(g.origin_title, []).append(f"\"{g.title}\"")
    for origin, titles in by_origin.items():
        joined = " e ".join(titles) if len(titles) <= 2 else ", ".join(titles[:-1]) + " e " + titles[-1]
        base = "que são a base" if len(titles) > 1 else "que é a base"
        parts.append(
            f"O app percebeu que {name} ainda está firmando {joined}, {base} para \"{origin}\". "
            f"Isso é comum e já entrou numa revisão curta dentro das aulas."
        )
    if f.needs_attention:
        parts.append(
            f"Vale incentivar um pouco mais de prática em {f.needs_attention.title} "
            f"(hoje em {f.needs_attention.mastery_pct}%)."
        )
    # Só o que os fatos sustentam: a direção e o tamanho da variação (sem prometer ações que não aconteceram).
    opener = "Nas últimas semanas"
    for direction, verb in (("subiu", "subiu"), ("caiu", "caiu um pouco")):
        trends = [t for t in f.trends if t.direction == direction]
        if trends:
            where = " e em ".join(t.chapter_title for t in trends)
            amounts = " e ".join(str(abs(t.delta_pp)) for t in trends)
            unit = "ponto" if len(trends) == 1 and abs(trends[0].delta_pp) == 1 else "pontos"
            parts.append(f"{opener}, o domínio em {where} {verb} ({amounts} {unit}).")
            opener = "No mesmo período"
    return " ".join(parts)


def render_teacher(f: ReportFacts) -> str:
    parts = [f"{f.student_name}: {f.answers_recent} respostas nos últimos {f.window_days} dias ({f.correct_recent} corretas)."]
    chapters = "; ".join(f"{c.title} {c.mastery_pct}% ({c.completed}/{c.total} nós)" for c in f.chapters)
    if chapters:
        parts.append(f"Domínio por capítulo: {chapters}.")
    if f.gaps:
        gaps = "; ".join(f"{g.node_id} {g.title} (origem {g.origin_node_id})" for g in f.gaps)
        parts.append(f"Lacunas do diagnóstico: {gaps}.")
    else:
        parts.append("Sem lacunas abertas no diagnóstico.")
    if f.days_since_last_activity is not None:
        parts.append(f"Última atividade: {_when(f.days_since_last_activity)}.")
    return " ".join(parts)


RENDERERS = {
    Audience.ALUNO: render_student,
    Audience.RESPONSAVEL: render_guardian,
    Audience.PROFESSOR: render_teacher,
}


def render(audience: Audience, facts: ReportFacts) -> str:
    return RENDERERS[audience](facts)


# Abaixo deste volume de respostas não há base para análise (quantidade mínima a definir no piloto).
MIN_ANSWERS_FOR_ANALYSIS = 5


def has_enough_data(total_answers: int) -> bool:
    return total_answers >= MIN_ANSWERS_FOR_ANALYSIS


def render_insufficient(audience: Audience, f: ReportFacts) -> str:
    name = _first_name(f.student_name)
    if audience == Audience.ALUNO:
        return f"Oi, {name}! Assim que você fizer mais algumas atividades, este espaço vai mostrar como você está indo."
    if audience == Audience.RESPONSAVEL:
        return (f"{name} ainda começou há pouco tempo no app. Com mais algumas atividades, este relatório passa a "
                f"mostrar os pontos fortes e o que está sendo reforçado.")
    return f"{f.student_name}: ainda há poucas respostas para uma análise; o relatório aparece com mais dados."
