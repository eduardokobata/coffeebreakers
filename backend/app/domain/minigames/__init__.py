"""Registro dos minijogos: cada jogo é um modelo (mecânica) + modo + habilidade BNCC."""

from dataclasses import dataclass

from app.domain.minigames.base import GameResult, Template, TemplateError, level_for_mastery
from app.domain.minigames.math_games import Balance, MemoryPairsMath, NumberLine
from app.domain.minigames.mixed_games import AnswerRain, MemoryPairsLP, SecretWord

_number_line, _pairs_math, _pairs_lp = NumberLine(), MemoryPairsMath(), MemoryPairsLP()
_balance, _rain, _word = Balance(), AnswerRain(), SecretWord()

IMPLEMENTATIONS: dict[tuple[str, str], Template] = {
    ("reta_numerica", "fracoes"): _number_line,
    ("reta_numerica", "decimais"): _number_line,
    ("reta_numerica", "inteiros"): _number_line,
    ("pares_memoria", "fracao_decimal"): _pairs_math,
    ("pares_memoria", "equivalentes"): _pairs_math,
    ("pares_memoria", "figuras"): _pairs_lp,
    ("balanca", "equacao"): _balance,
    ("balanca", "variavel"): _balance,
    ("chuva_respostas", "multiplos"): _rain,
    ("chuva_respostas", "maior_metade"): _rain,
    ("chuva_respostas", "verbos"): _rain,
    ("chuva_respostas", "grafia"): _rain,
    ("palavra_secreta", "ortografia"): _word,
}


@dataclass(frozen=True)
class GameDef:
    template_id: str
    mode: str
    node_id: str

    @property
    def impl(self) -> Template:
        return IMPLEMENTATIONS[(self.template_id, self.mode)]


GAMES: list[GameDef] = [
    GameDef("reta_numerica", "fracoes", "EF06MA08"),
    GameDef("reta_numerica", "decimais", "EF06MA01"),
    GameDef("reta_numerica", "inteiros", "EF07MA03"),
    GameDef("pares_memoria", "fracao_decimal", "EF06MA08"),
    GameDef("pares_memoria", "equivalentes", "EF06MA07"),
    GameDef("pares_memoria", "figuras", "EF67LP38"),
    GameDef("balanca", "equacao", "EF07MA18"),
    GameDef("balanca", "variavel", "EF07MA13"),
    GameDef("chuva_respostas", "multiplos", "EF06MA05"),
    GameDef("chuva_respostas", "maior_metade", "EF06MA07"),
    GameDef("chuva_respostas", "verbos", "EF06LP04"),
    GameDef("chuva_respostas", "grafia", "EF67LP32"),
    GameDef("palavra_secreta", "ortografia", "EF67LP32"),
]


def find_game(template_id: str, mode: str, node_id: str) -> GameDef:
    for g in GAMES:
        if (g.template_id, g.mode, g.node_id) == (template_id, mode, node_id):
            return g
    raise TemplateError(f"jogo inexistente: {template_id}/{mode}/{node_id}")


__all__ = ["GAMES", "GameDef", "GameResult", "IMPLEMENTATIONS", "TemplateError", "find_game", "level_for_mastery"]
