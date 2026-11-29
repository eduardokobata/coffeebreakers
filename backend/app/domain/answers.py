"""Correção de respostas do banco curado (o gabarito sempre vem do banco ou do professor)."""

import re
from fractions import Fraction

_NUMERIC = re.compile(r"^[+-]?\d+(?:[.,]\d+)?(?:/\d+)?$")


def parse_numeric(text: str) -> Fraction | None:
    t = text.strip().replace("−", "-").replace(" ", "")
    if not _NUMERIC.match(t):
        return None
    if "/" in t:
        num, den = t.split("/")
        if int(den) == 0:
            return None
        return Fraction(num.replace(",", ".")) / int(den)
    # "3.250" com ponto de milhar não é aceito; decimais usam vírgula ou ponto com até 2 casas
    return Fraction(t.replace(",", "."))


def normalize_text(text: str) -> str:
    return " ".join(text.replace("−", "-").strip().lower().split())


def is_correct(kind: str, expected: str, given: str) -> bool:
    if kind == "numerica":
        a, b = parse_numeric(expected), parse_numeric(given)
        return a is not None and b is not None and a == b
    return normalize_text(expected) == normalize_text(given)
