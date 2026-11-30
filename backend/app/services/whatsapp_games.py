"""Adaptadores textuais dos minijogos para o canal WhatsApp."""

import re

from sqlalchemy.orm import Session

from app.domain.minigames import find_game
from app.models import MinigameSession, MinigameVariant, WhatsAppConversation
from app.services import minigame_service


def _conversation(db: Session, student_id: str) -> WhatsAppConversation:
    row = db.get(WhatsAppConversation, student_id)
    if row is None:
        row = WhatsAppConversation(student_id=student_id)
        db.add(row)
        db.flush()
    return row


def menu(db: Session, student_id: str) -> str:
    games = {}
    for game in minigame_service.catalog(db, student_id):
        if game["available"]:
            games.setdefault(game["template_id"], game["title"])
    if not games:
        return "Nenhum minijogo está liberado agora. Envie COMEÇAR para estudar."
    choices = "\n".join(f"• {name}: JOGAR {key}" for key, name in games.items())
    return "Minijogos disponíveis:\n" + choices


def _render(template_id: str, public: dict) -> str:
    if template_id == "reta_numerica":
        positions = [public["min"] + (public["max"] - public["min"]) * i / 3 for i in range(4)]
        labels = " | ".join(f"{i + 1}={value:g}" for i, value in enumerate(positions))
        items = "\n".join(f"{i + 1}) {item['label']}" for i, item in enumerate(public["items"]))
        return f"Reta numérica\nPosições: {labels}\n{items}\nResponda uma posição por item, ex.: 2 4 1."
    if template_id == "pares_memoria":
        cards = "\n".join(f"{i + 1}) {card['text']}" for i, card in enumerate(public["cards"]))
        return f"Pares de memória\n{cards}\nEnvie os pares, ex.: 1-4,2-3."
    if template_id == "balanca":
        return (f"Balança: {public['a']}×x + {public['b']} = {public['c']}\n"
                f"Qual valor de x equilibra? Você tem {public['max_attempts']} tentativas.")
    if template_id == "chuva_respostas":
        items = "\n".join(f"{i + 1}) {item['label']}" for i, item in enumerate(public["items"]))
        return f"Rodada rápida: {public['rule']}\n{items}\nEnvie os números escolhidos separados por vírgula."
    if template_id == "palavra_secreta":
        return (f"Palavra secreta ({public['length']} letras). Dica: {public['hint']}\n"
                f"Envie um palpite. Você tem {public['max_attempts']} tentativas.")
    raise ValueError("minijogo não suportado")


def start(db: Session, student_id: str, requested: str) -> str:
    requested = requested.lower().strip().replace(" ", "_")
    options = [item for item in minigame_service.catalog(db, student_id)
               if item["available"] and item["template_id"] == requested]
    if not options:
        return "Esse minijogo não está disponível. Envie JOGOS para ver as opções."
    item = options[0]
    started = minigame_service.start(db, student_id, item["template_id"], item["mode"], item["node_id"])
    row = _conversation(db, student_id)
    row.phase, row.minigame_session_id, row.game_state = "minijogo", started["session_id"], {}
    db.commit()
    return _render(item["template_id"], started["public"])


def _numbers(text: str) -> list[int]:
    return [int(value) for value in re.findall(r"\d+", text)]


def _submission(template_id: str, public: dict, text: str) -> dict:
    values = _numbers(text)
    if template_id == "reta_numerica":
        if len(values) != len(public["items"]) or any(value not in {1, 2, 3, 4} for value in values):
            raise ValueError("envie uma posição de 1 a 4 para cada item")
        lo, hi = public["min"], public["max"]
        return {"positions": {item["id"]: lo + (hi - lo) * (value - 1) / 3
                              for item, value in zip(public["items"], values)}}
    if template_id == "pares_memoria":
        pairs = re.findall(r"(\d+)\s*[-/]\s*(\d+)", text)
        if not pairs:
            raise ValueError("envie pares como 1-4,2-3")
        matched, flips = set(), 0
        for left, right in pairs:
            a, b = int(left) - 1, int(right) - 1
            if a < 0 or b < 0 or a >= len(public["cards"]) or b >= len(public["cards"]) or a == b:
                continue
            flips += 2
            if public["cards"][a]["pair"] == public["cards"][b]["pair"]:
                matched.add(public["cards"][a]["pair"])
        return {"matched": list(matched), "flips": flips}
    if template_id == "balanca":
        if not values:
            raise ValueError("envie um número para x")
        return {"attempts": values}
    if template_id == "chuva_respostas":
        return {"tapped": [public["items"][value - 1]["id"] for value in values if 0 < value <= len(public["items"])]}
    raise ValueError("envie uma palavra como palpite")


def answer(db: Session, student_id: str, text: str) -> str:
    row = _conversation(db, student_id)
    if row.phase != "minijogo" or not row.minigame_session_id:
        return "Envie JOGOS para escolher um minijogo."
    session = db.get(MinigameSession, row.minigame_session_id)
    variant = db.get(MinigameVariant, session.variant_id) if session else None
    if not session or not variant:
        row.phase, row.minigame_session_id = "pronto", None
        db.commit()
        return "Essa partida não foi encontrada. Envie JOGOS."
    if variant.template_id == "palavra_secreta":
        guessed = minigame_service.guess(db, student_id, session.id, text)
        colors = {"certo": "🟩", "presente": "🟨", "ausente": "⬛"}
        line = "".join(colors[color] for color in guessed["colors"])
        if not guessed["solved"] and guessed["attempts_left"]:
            return f"{guessed['guess']}: {line}\nTente outra palavra."
    else:
        try:
            result = minigame_service.finish(db, student_id, session.id, _submission(variant.template_id, session.public, text))
        except ValueError as exc:
            return str(exc)
        row.phase, row.minigame_session_id, row.game_state = "pronto", None, {}
        db.commit()
        return f"{result['summary']}\n+{result['xp_gained']} Chispas ✨ Desafio final preparado."
    result = minigame_service.finish(db, student_id, session.id, {})
    row.phase, row.minigame_session_id, row.game_state = "pronto", None, {}
    db.commit()
    return f"{result['summary']}\n+{result['xp_gained']} Chispas ✨ Desafio final preparado."
