"""Verificação automática de rascunhos de questões gerados por LLM (antes da revisão humana).

O LLM sugere enunciado, alternativas, gabarito e resolução; o código confere o que
dá para conferir sem julgamento humano:
- formato (tipo, nível 1..5, 3 a 5 alternativas distintas, gabarito entre elas);
- gabarito numérico legível pelo corretor do banco;
- toda conta "a op b = c" no enunciado e na resolução;
- contas diretas ("Quanto é 3/4 - 1/4?") refeitas por código e comparadas ao gabarito;
- a resolução precisa terminar no mesmo gabarito;
- nada de repetir uma questão que já está no banco.
Passar aqui não aprova a questão: ela continua em revisão até um educador decidir.
"""

import re
from dataclasses import dataclass, replace
from fractions import Fraction

from app.domain.answers import normalize_text, parse_numeric
from app.domain.grounding import _apply, check_arithmetic, parse_number
from app.llm.base import QuestionDraft

KINDS = ("multipla_escolha", "numerica")
MIN_OPTIONS, MAX_OPTIONS = 3, 5
MIN_STEM, MAX_STEM = 15, 800

_NUM = r"-?\d+(?:,\d+)?(?:/\d+)?"
_DIRECT = re.compile(
    rf"(?:quanto\s+(?:é|e|vale|dá|da)|calcule|qual\s+(?:é\s+)?o\s+resultado\s+de|resolva)\s*:?\s*"
    rf"({_NUM})\s*([+\-−×x*÷:])\s*({_NUM})\s*\??\s*$",
    re.IGNORECASE,
)
_ANY_NUMBER = re.compile(r"-?\d+(?:[.,]\d+)?(?:/\d+)?")


@dataclass(frozen=True)
class DraftCheck:
    ok: bool
    problems: list[str]
    draft: QuestionDraft  # com o gabarito normalizado (texto exato da alternativa)


def normalize_stem(text: str) -> str:
    return re.sub(r"[^\w]+", " ", normalize_text(text)).strip()


def _direct_result(stem: str) -> Fraction | None:
    m = _DIRECT.search(stem.strip())
    if not m:
        return None
    a, op, b = m.groups()
    try:
        return _apply(parse_number(a), op.strip(), parse_number(b))
    except (ValueError, ZeroDivisionError):
        return None


def _numbers_in(text: str) -> set[Fraction]:
    out = set()
    for raw in _ANY_NUMBER.findall(text):
        value = parse_numeric(raw)
        if value is not None:
            out.add(value)
    return out


def check_draft(draft: QuestionDraft, existing_stems: set[str] = frozenset()) -> DraftCheck:
    problems: list[str] = []
    stem = " ".join(draft.stem.split())
    solution = (draft.solution or "").strip()
    answer = draft.answer.strip()
    options = tuple(o.strip() for o in (draft.options or ()) if o and o.strip())

    if draft.kind not in KINDS:
        problems.append(f"tipo inválido: {draft.kind!r}")
    if not MIN_STEM <= len(stem) <= MAX_STEM:
        problems.append(f"enunciado com tamanho fora do esperado ({len(stem)} caracteres)")
    if not isinstance(draft.difficulty, int) or not 1 <= draft.difficulty <= 5:
        problems.append(f"nível de dificuldade inválido: {draft.difficulty!r}")
    if not answer:
        problems.append("sem gabarito")
    if not solution:
        problems.append("sem resolução comentada")

    if draft.kind == "multipla_escolha":
        normalized = [normalize_text(o) for o in options]
        if not MIN_OPTIONS <= len(options) <= MAX_OPTIONS:
            problems.append(f"múltipla escolha precisa de {MIN_OPTIONS} a {MAX_OPTIONS} alternativas ({len(options)})")
        if len(set(normalized)) != len(normalized):
            problems.append("alternativas repetidas")
        matches = [o for o in options if normalize_text(o) == normalize_text(answer)]
        if len(matches) != 1:
            problems.append("o gabarito não é exatamente uma das alternativas")
        else:
            answer = matches[0]
    elif draft.kind == "numerica":
        if options:
            problems.append("questão numérica não deve ter alternativas")
        options = ()
        if answer and parse_numeric(answer) is None:
            problems.append(f"gabarito numérico ilegível para o corretor: {answer!r}")

    problems += check_arithmetic(stem) + check_arithmetic(solution)

    expected = _direct_result(stem)
    if expected is not None:
        given = parse_numeric(answer)
        if given is None or given != expected:
            problems.append(f"conta do enunciado não bate com o gabarito (o código calculou {expected})")

    if answer and solution:
        given = parse_numeric(answer) if draft.kind == "numerica" else None
        in_solution = (given in _numbers_in(solution)) if given is not None else (
            normalize_text(answer) in normalize_text(solution))
        if not in_solution:
            problems.append("a resolução não chega ao gabarito informado")

    if normalize_stem(stem) in existing_stems:
        problems.append("questão repetida (já existe no banco)")

    clean = replace(draft, stem=stem, solution=solution, answer=answer, options=options or None)
    return DraftCheck(not problems, problems, clean)
