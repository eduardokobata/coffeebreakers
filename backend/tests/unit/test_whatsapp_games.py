import random

import pytest

from app.domain.minigames import GAMES
from app.services import whatsapp_games


@pytest.mark.parametrize("game", GAMES, ids=lambda game: game.template_id + "-" + game.mode)
def test_every_game_has_a_short_textual_presentation(game):
    params = game.impl.generate(game.mode, 1, random.Random(7))
    public = game.impl.public(params, random.Random(7))
    message = whatsapp_games._render(game.template_id, public)
    assert message
    assert len(message) < 4096


def test_number_line_uses_numbered_positions_without_exposing_answers():
    public = {"min": 0, "max": 1, "items": [{"id": "a", "label": "1/2"}, {"id": "b", "label": "3/4"}]}
    assert "1=0" in whatsapp_games._render("reta_numerica", public)
    assert whatsapp_games._submission("reta_numerica", public, "2 3") == {
        "positions": {"a": pytest.approx(1 / 3), "b": pytest.approx(2 / 3)}
    }


def test_memory_and_rain_parse_numbered_choices():
    cards = [{"pair": "x", "text": "a"}, {"pair": "x", "text": "b"}, {"pair": "y", "text": "c"}]
    assert whatsapp_games._submission("pares_memoria", {"cards": cards}, "1-2") == {"matched": ["x"], "flips": 2}
    rain = {"items": [{"id": "a"}, {"id": "b"}]}
    assert whatsapp_games._submission("chuva_respostas", rain, "1, 2") == {"tapped": ["a", "b"]}
