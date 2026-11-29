"""Contrato dos minijogos parametrizados.

Os jogos são montados a partir de modelos (templates), nunca gerados como código
novo. Cada variação (parâmetros) passa por autoverificação antes de ficar
jogável. A pontuação é calculada no servidor a partir dos parâmetros privados;
o cliente recebe só a versão pública (sem gabarito).
"""

import random
from dataclasses import dataclass, field
from typing import Any, Protocol


class TemplateError(ValueError):
    pass


@dataclass(frozen=True)
class GameResult:
    score: float  # 0..1
    items: list[dict] = field(default_factory=list)
    summary: str = ""


class Template(Protocol):
    id: str
    title: str
    mechanic: str
    modes: dict[str, str]  # modo -> descrição

    def generate(self, mode: str, level: int, rng: random.Random) -> dict[str, Any]: ...

    def validate(self, params: dict[str, Any]) -> list[str]: ...

    def public(self, params: dict[str, Any], rng: random.Random) -> dict[str, Any]: ...

    def score(self, params: dict[str, Any], public: dict[str, Any], submission: dict[str, Any]) -> GameResult: ...

    def simulate(self, params: dict[str, Any], public: dict[str, Any], skill: float, rng: random.Random) -> dict[str, Any]:
        """Submissão sintética de um aluno com dada habilidade (usada só no seed)."""
        ...


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def level_for_mastery(mastery: float) -> int:
    if mastery < 0.4:
        return 1
    if mastery < 0.7:
        return 2
    return 3
