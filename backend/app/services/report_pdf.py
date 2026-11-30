"""Exportação dos relatórios em PDF (fpdf2, sem dependências de sistema).

As fontes padrão do PDF cobrem latin-1 (acentos do português), mas não aspas
curvas, setas ou emojis; o texto passa por uma conversão segura antes.
Toda exportação leva um aviso de privacidade: o PDF tira os dados da criança do app.
"""

import math

from fpdf import FPDF

BLUE = (37, 99, 235)
LIGHT_BLUE = (191, 219, 254)
TRACK = (226, 232, 240)
INK = (11, 11, 11)
MUTED = (82, 81, 78)
AUDIENCE_TITLE = {"aluno": "Relatório do aluno", "responsavel": "Relatório para a família", "professor": "Relatório para o professor"}
DISCIPLINES = (("matematica", "Matemática"), ("lingua_portuguesa", "Língua Portuguesa"))
PRIVACY = ("Documento com dados de uma criança. Compartilhe apenas com quem cuida dela. "
           "Dados sintéticos de demonstração (PoC).")

_REPLACE = {"“": '"', "”": '"', "‘": "'", "’": "'", "—": "-", "–": "-", "−": "-", "→": "->", "…": "...",
            "✓": "v", "✗": "x"}


def latin1(text: str) -> str:
    for a, b in _REPLACE.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


class _Pdf(FPDF):
    def footer(self) -> None:
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*MUTED)
        self.multi_cell(0, 4, latin1(f"{PRIVACY}  Página {self.page_no()}"), align="C")


def _new(title: str, subtitle: str) -> _Pdf:
    pdf = _Pdf(format="A4")
    pdf.set_auto_page_break(True, margin=20)
    pdf.add_page()
    pdf.set_text_color(*INK)
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, latin1(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(0, 5, latin1(subtitle), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_text_color(*INK)
    return pdf


def _heading(pdf: FPDF, text: str) -> None:
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, latin1(text), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)


def _bar(pdf: FPDF, label: str, value: float, right: str) -> None:
    """Barra de domínio com marcas em 50% e 80%."""
    x, y, w = pdf.l_margin, pdf.get_y(), pdf.w - pdf.l_margin - pdf.r_margin
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(w * 0.6, 5, latin1(label))
    pdf.cell(w * 0.4, 5, latin1(right), align="R", new_x="LMARGIN", new_y="NEXT")
    by = pdf.get_y() + 0.5
    pdf.set_fill_color(*TRACK)
    pdf.rect(x, by, w, 2.5, style="F")
    pdf.set_fill_color(*BLUE)
    pdf.rect(x, by, w * max(0.0, min(1.0, value)), 2.5, style="F")
    pdf.set_draw_color(*MUTED)
    for t in (0.5, 0.8):
        pdf.line(x + w * t, by - 0.8, x + w * t, by + 3.3)
    pdf.set_y(by + 5)


def _radar(pdf: FPDF, chapters: list[dict], title: str) -> None:
    """Radar de uma série (domínio por capítulo), com grade e rótulos."""
    n = len(chapters)
    if n < 3:
        return
    r = 26
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 5, latin1(title), align="C", new_x="LMARGIN", new_y="NEXT")
    cx, cy = pdf.w / 2, pdf.get_y() + r * 1.25 + 4  # espaço para o rótulo do topo não encostar no título

    def point(i: int, scale: float) -> tuple[float, float]:
        ang = -math.pi / 2 + 2 * math.pi * i / n
        return cx + r * scale * math.cos(ang), cy + r * scale * math.sin(ang)

    pdf.set_draw_color(205, 205, 200)
    pdf.set_line_width(0.2)
    for ring in (0.25, 0.5, 0.75, 1.0):
        pdf.polygon([point(i, ring) for i in range(n)], style="D")
    for i in range(n):
        pdf.line(cx, cy, *point(i, 1.0))
    pts = [point(i, max(0.02, c["mastery_pct"] / 100)) for i, c in enumerate(chapters)]
    with pdf.local_context(fill_opacity=0.2):
        pdf.set_fill_color(*BLUE)
        pdf.polygon(pts, style="F")
    pdf.set_draw_color(*BLUE)
    pdf.set_line_width(0.6)
    pdf.polygon(pts, style="D")
    pdf.set_line_width(0.2)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*MUTED)
    for i, c in enumerate(chapters):
        lx, ly = point(i, 1.12)
        label = latin1(f"{c['title']} ({c['mastery_pct']}%)")
        tw = pdf.get_string_width(label)
        # rótulos à esquerda terminam na ponta do eixo; à direita começam nela; no eixo vertical, centralizados
        x = lx - tw if lx < cx - 1 else lx if lx > cx + 1 else lx - tw / 2
        y = ly - 1 if ly < cy - 1 else ly + 3 if ly > cy + 1 else ly + 1
        pdf.text(x, y, label)
    pdf.set_text_color(*INK)
    pdf.set_y(cy + r + 12)


def student_report(report: dict, student_name: str, grade: int | None) -> bytes:
    facts = report["facts"]
    audience = report["audience"]
    pdf = _new(
        f"{AUDIENCE_TITLE[audience]}: {student_name}",
        f"{grade}º ano · relatório de {report['day']} · {report['generator_label']}" if grade else report["day"],
    )
    _heading(pdf, "Resumo")
    pdf.multi_cell(0, 5.5, latin1(report["text"]), new_x="LMARGIN", new_y="NEXT")

    for disc, title in DISCIPLINES:
        chapters = [c for c in facts["chapters"] if c["discipline"] == disc]
        if not chapters:
            continue
        _heading(pdf, f"{title}: domínio por capítulo")
        for c in chapters:
            _bar(pdf, c["title"], c["mastery_pct"] / 100, f"{c['mastery_pct']}% · {c['completed']}/{c['total']} habilidades")
        if pdf.get_y() > pdf.h - 95:
            pdf.add_page()
        _radar(pdf, chapters, f"Radar · {title}")

    if facts["gaps"]:
        _heading(pdf, "Bases em reforço" if audience != "professor" else "Lacunas encontradas pelo diagnóstico")
        for g in facts["gaps"]:
            code = f"{g['node_id']} " if audience == "professor" else ""
            pdf.multi_cell(0, 5, latin1(f"- {code}{g['title']} ({g['chapter_title']}), base de \"{g['origin_title']}\""),
                           new_x="LMARGIN", new_y="NEXT")
    if facts["trends"]:
        _heading(pdf, "Tendências")
        for t in facts["trends"]:
            word = {"subiu": "subiu", "caiu": "caiu", "estavel": "ficou estável"}[t["direction"]]
            pdf.multi_cell(0, 5, latin1(f"- {t['chapter_title']}: {word} ({t['delta_pp']:+d} pontos)"),
                           new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def _range_bar(pdf: FPDF, label: str, low: float, mid: float, high: float, right: str) -> None:
    """Faixa mínimo-máximo do domínio de um capítulo, com a média marcada."""
    x, w = pdf.l_margin, pdf.w - pdf.l_margin - pdf.r_margin
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(w * 0.6, 5, latin1(label))
    pdf.set_text_color(*MUTED)
    pdf.cell(w * 0.4, 5, latin1(right), align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(*INK)
    by = pdf.get_y() + 0.5
    pdf.set_fill_color(*TRACK)
    pdf.rect(x, by, w, 2.5, style="F")
    pdf.set_fill_color(*LIGHT_BLUE)
    pdf.rect(x + w * low, by, max(0.6, w * (high - low)), 2.5, style="F")
    pdf.set_fill_color(*BLUE)
    pdf.rect(x + w * mid - 0.8, by - 0.8, 1.6, 4.1, style="F")
    pdf.set_draw_color(*MUTED)
    pdf.line(x + w * 0.5, by - 0.8, x + w * 0.5, by + 3.3)
    pdf.set_y(by + 5)


def _para(pdf: FPDF, text: str, size: int = 10) -> None:
    pdf.set_font("Helvetica", "", size)
    pdf.multi_cell(0, 5, latin1(text), new_x="LMARGIN", new_y="NEXT")


def _pct(v: float) -> str:
    return f"{round(v * 100)}%"


def class_report(dashboard: dict, teacher_name: str, day: str) -> bytes:
    cls = dashboard["class"]
    students = dashboard["students"]
    n = len(students)
    pdf = _new(f"Turma {cls['name']}: relatório da turma",
               f"Professor(a) {teacher_name} · {day} · {cls['consented']} alunos com consentimento")

    # Resumo executivo: o que pede ação primeiro.
    at_risk = [s for s in students if s.get("at_risk")]
    away5 = [s for s in students if s["days_since_last_activity"] is None or s["days_since_last_activity"] >= 5]
    regular = sum(1 for s in students if s.get("active_days_week", 0) >= 3)
    adherence = dashboard.get("homework_adherence") or {}
    status = dashboard.get("status") or {}
    _heading(pdf, "Resumo")
    lines = [
        f"{len(at_risk)} aluno(s) com domínio baixo ou intermediário ainda sem reforço ativo.",
        f"{len(away5)} aluno(s) sem atividade há 5 dias ou mais.",
        f"{regular} de {n} aluno(s) praticaram em 3 dias ou mais na última semana.",
    ]
    if adherence.get("rate") is not None:
        lines.append(f"Tarefas: {adherence['completed']} de {adherence['assigned']} entregas concluídas "
                     f"({_pct(adherence['rate'])}); {adherence.get('overdue', 0)} tarefa(s) vencida(s) com pendências.")
    if status:
        lines.append(f"Nivelamento concluído por {status.get('placement_done', 0)} aluno(s); "
                     f"{status.get('placement_pending', 0)} pendente(s); "
                     f"{status.get('consent_pending', 0)} aguardando autorização do responsável.")
    for line in lines:
        _para(pdf, f"- {line}")

    _heading(pdf, "Domínio por capítulo: mínimo, média e máximo")
    _para(pdf, "A faixa clara vai do menor ao maior domínio da turma; o traço azul é a média.", 9)
    pdf.ln(1)
    for c in dashboard["chapters"]:
        low, high = c.get("min", c["class_mastery"]), c.get("max", c["class_mastery"])
        below = c.get("below_low", 0)
        right = f"mín. {_pct(low)} · média {_pct(c['class_mastery'])} · máx. {_pct(high)}"
        if below:
            right += f" · {below} abaixo de 50%"
        _range_bar(pdf, c["title"], low, c["class_mastery"], high, right)

    _heading(pdf, "Habilidades com mais alunos em domínio baixo")
    skills = dashboard.get("skills") or []
    if not skills:
        _para(pdf, "Nenhuma habilidade liberada com domínio abaixo de 50%.")
    for sk in skills[:8]:
        names = ", ".join(p["name"] for p in sk["people"])
        _para(pdf, f"- {sk['id']} {sk['title']} ({sk['chapter']}): {sk['count']} aluno(s), {_pct(sk['share'])} da turma - {names}")

    bottlenecks = dashboard.get("bottlenecks") or []
    if bottlenecks:
        _heading(pdf, "Gargalos de pré-requisito")
        for b in bottlenecks:
            targets = ", ".join(t["title"] for t in b["targets"])
            names = ", ".join(p["name"] for p in b["people"])
            _para(pdf, f"- {b['base']['title']} ({b['base']['id']}) trava {targets}: {b['count']} aluno(s) - {names}")

    _heading(pdf, "Lacunas da turma em destaque")
    if not dashboard["gaps"]:
        _para(pdf, "Nenhuma lacuna recorrente nos últimos 30 dias.")
    for g in dashboard["gaps"]:
        _para(pdf, f"- {g['node_id']} {g['title']} ({g['chapter']}): {g['count']} aluno(s) - {', '.join(g['students'])}")

    _heading(pdf, "Alertas")
    stuck = [(s["name"], x) for s in students for x in s.get("stuck", [])]
    if away5:
        _para(pdf, "- Sem atividade há 5 dias ou mais: " + ", ".join(s["name"] for s in away5) + ".")
    if stuck:
        _para(pdf, "- Muitas tentativas sem avançar: " + "; ".join(
            f"{name} em {x['title']} ({x['attempts']} tentativas)" for name, x in stuck) + ".")
    for h in dashboard.get("homeworks", []):
        if h["targets"] and h["completed"] < h["targets"]:
            _para(pdf, f"- Tarefa \"{h['title']}\": {h['completed']} de {h['targets']} concluíram.")
    if not (away5 or stuck or any(h["targets"] and h["completed"] < h["targets"] for h in dashboard.get("homeworks", []))):
        _para(pdf, "Nenhum alerta no momento.")

    _heading(pdf, "Alunos")
    pdf.set_font("Helvetica", "B", 9)
    widths = (62, 26, 24, 26, 42)
    for w, h in zip(widths, ("Aluno", "Domínio médio", "Em reforço", "Dias ativos (7)", "Última atividade")):
        pdf.cell(w, 6, latin1(h), border="B")
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for s in students:
        days = s["days_since_last_activity"]
        last = "sem atividade" if days is None else "hoje" if days == 0 else f"há {days} dia(s)"
        row = (s["name"], _pct(s.get("mastery_avg", 0)), str(s["remediation_nodes"]), str(s.get("active_days_week", 0)), last)
        for w, v in zip(widths, row):
            pdf.cell(w, 6, latin1(v))
        pdf.ln()
    return bytes(pdf.output())
