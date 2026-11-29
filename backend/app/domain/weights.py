"""Pesos de questões multi-habilidade.

Cada questão marca 1+ habilidades (nós BNCC) com peso 1 ou 2. Os pesos são
normalizados por questão: pesos 2 e 1 viram 2/3 e 1/3 da atualização.
"""

from collections.abc import Sequence
from dataclasses import dataclass

ALLOWED_WEIGHTS = (1, 2)


class WeightError(ValueError):
    pass


@dataclass(frozen=True)
class SkillTag:
    node_id: str
    weight: int


def validate_tags(tags: Sequence[SkillTag]) -> None:
    if not tags:
        raise WeightError("a questão precisa de pelo menos uma habilidade")
    seen: set[str] = set()
    for tag in tags:
        if tag.weight not in ALLOWED_WEIGHTS:
            raise WeightError(f"peso {tag.weight!r} inválido para {tag.node_id}; use 1 ou 2")
        if tag.node_id in seen:
            raise WeightError(f"habilidade {tag.node_id} repetida na mesma questão")
        seen.add(tag.node_id)


def normalize(tags: Sequence[SkillTag]) -> dict[str, float]:
    """Fração da atualização que cada habilidade recebe (soma = 1)."""
    validate_tags(tags)
    total = sum(t.weight for t in tags)
    return {t.node_id: t.weight / total for t in tags}


def investigation_order(tags: Sequence[SkillTag]) -> list[str]:
    """Ordem para investigar um erro: maior peso primeiro, empate pela ordem declarada."""
    validate_tags(tags)
    return [t.node_id for t in sorted(tags, key=lambda t: -t.weight)]


def primary_skill(tags: Sequence[SkillTag]) -> str:
    return investigation_order(tags)[0]
