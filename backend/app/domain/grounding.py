"""Verificações automáticas de conteúdo gerado (explicações, variações).

- Aritmética: toda conta "a op b = c" no texto é refeita por código.
- Ancoragem: o texto precisa usar termos do corpus de livros autorizados do nó.
Se falhar, o aluno vê a variante aprovada.
"""

import re
import unicodedata
from dataclasses import dataclass
from fractions import Fraction

_NUM = r"\d+(?:,\d+)?(?:/\d+)?"
# ":" só conta como divisão com espaços dos dois lados ("8 : 2"); "denominador 24: 3/8" é pontuação.
ARITHMETIC = re.compile(
    rf"(?<![\d/,])({_NUM})(\s+:\s+|\s*[+\-−×x*÷]\s*)({_NUM})\s*=\s*(-?{_NUM})(?![\d/])"
)

MIN_ANCHOR_HITS = 2


@dataclass(frozen=True)
class GroundingResult:
    ok: bool
    problems: list[str]


def parse_number(text: str) -> Fraction:
    text = text.replace("−", "-")
    if "/" in text:
        num, den = text.split("/")
        return Fraction(int(num), int(den))
    return Fraction(text.replace(",", "."))


def _apply(a: Fraction, op: str, b: Fraction) -> Fraction | None:
    if op == "+":
        return a + b
    if op in ("-", "−"):
        return a - b
    if op in ("×", "x", "*"):
        return a * b
    if op in ("÷", ":"):
        return None if b == 0 else a / b
    return None


def check_arithmetic(text: str) -> list[str]:
    problems = []
    for m in ARITHMETIC.finditer(text):
        a, op, b, c = m.groups()
        op = op.strip()
        expected = _apply(parse_number(a), op, parse_number(b))
        if expected is None or expected != parse_number(c):
            problems.append(f"conta incorreta: {m.group(0).strip()}")
    return problems


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def check_anchoring(text: str, anchor_terms: set[str], min_hits: int = MIN_ANCHOR_HITS) -> list[str]:
    if not anchor_terms:
        return ["nó sem corpus de ancoragem cadastrado"]
    plain = _normalize(text)
    hits = {t for t in anchor_terms if _normalize(t) in plain}
    needed = min(min_hits, len(anchor_terms))
    if len(hits) < needed:
        return [f"pouca ancoragem no corpus autorizado ({len(hits)}/{needed} termos)"]
    return []


def verify_generated(text: str, anchor_terms: set[str]) -> GroundingResult:
    problems = check_arithmetic(text) + check_anchoring(text, anchor_terms)
    return GroundingResult(not problems, problems)
