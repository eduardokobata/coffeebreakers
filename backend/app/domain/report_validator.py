"""Validador factual dos relatórios.

Regras do design: o redator não pode inventar afirmações, e a redação das
lacunas é calma. Verificações:
- todo número no texto deve existir nos fatos;
- todo código BNCC citado deve ser de uma lacuna/origem presente nos fatos;
- sem palavras alarmantes ou depreciativas.
Se o texto falhar, o serviço usa o template determinístico.
"""

import re
import unicodedata
from dataclasses import dataclass

from app.domain.report_facts import ReportFacts

BNCC_CODE = re.compile(r"\bEF\d{2}[A-Z]{2}\d{2}\b")
NUMBER = re.compile(r"\d+(?:[.,]\d+)?")

ALARMING_WORDS = (
    "fracass",
    "pessim",
    "ruim",
    "reprovad",
    "burr",
    "preocupante",
    "alarmante",
    "grave",
    "incapaz",
    "atrasad",
)


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    problems: list[str]


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def allowed_numbers(f: ReportFacts) -> set[str]:
    nums: set[int] = {f.answers_recent, f.correct_recent, f.window_days, f.level, f.xp, *f.extra_numbers}
    if f.days_since_last_activity is not None:
        nums.add(f.days_since_last_activity)
    for c in f.chapters:
        nums.update((c.mastery_pct, c.completed, c.total))
    for t in f.trends:
        nums.update((t.delta_pp, abs(t.delta_pp)))
    return {str(n) for n in nums}


def allowed_codes(f: ReportFacts) -> set[str]:
    return {g.node_id for g in f.gaps} | {g.origin_node_id for g in f.gaps}


def _known_names(f: ReportFacts) -> list[str]:
    names = [f.student_name, *(c.title for c in f.chapters)]
    for g in f.gaps:
        names += [g.title, g.origin_title, g.chapter_title]
    # Mais longos primeiro, para remover "Equações do 1º grau" antes de "Equações"
    return sorted({n for n in names if n}, key=len, reverse=True)


def validate(text: str, facts: ReportFacts) -> ValidationResult:
    problems: list[str] = []

    codes = set(BNCC_CODE.findall(text))
    for code in sorted(codes - allowed_codes(facts)):
        problems.append(f"habilidade citada sem estar nos fatos: {code}")

    # Números que fazem parte de nomes conhecidos (ex.: "1º grau") não contam.
    scrubbed = BNCC_CODE.sub(" ", text)
    for name in _known_names(facts):
        scrubbed = scrubbed.replace(name, " ")
    allowed = allowed_numbers(facts)
    for num in NUMBER.findall(scrubbed):
        normalized = num.replace(",", ".")
        if normalized.endswith(".0"):
            normalized = normalized[:-2]
        if normalized not in allowed:
            problems.append(f"número sem base nos fatos: {num}")

    plain = _strip_accents(text.lower())
    for word in ALARMING_WORDS:
        if word in plain:
            problems.append(f"linguagem alarmante: {word}")

    return ValidationResult(not problems, problems)
