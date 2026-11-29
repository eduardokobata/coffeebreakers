"""Minijogos com modos de Matemática e de Português: chuva de respostas, pares (LP) e palavra secreta."""

import random
import unicodedata
from fractions import Fraction
from typing import Any

from app.domain.minigames import banks
from app.domain.minigames.base import GameResult, clamp01
from app.domain.minigames.math_games import frac_label, memory_public, memory_score, memory_simulate, parse_label

HALF = Fraction(1, 2)
WRONG_TAP_PENALTY = 0.5

# --- chuva de respostas -----------------------------------------------------------


class AnswerRain:
    """Mecânica de arcade: itens caem e você toca só nos que seguem a regra."""

    id = "chuva_respostas"
    title = "Chuva de respostas"
    mechanic = "Os itens vão caindo: toque só nos que seguem a regra antes que cheguem ao chão."
    modes = {
        "multiplos": "múltiplos de um número",
        "maior_metade": "frações maiores que 1/2",
        "verbos": "verbos",
        "grafia": "palavras escritas corretamente",
    }

    def generate(self, mode: str, level: int, rng: random.Random) -> dict[str, Any]:
        n = 10 + 2 * level
        duration = {1: 35, 2: 30, 3: 25}[level]
        items: list[dict] = []
        if mode == "multiplos":
            k = rng.choice({1: [2, 3, 5], 2: [3, 4, 6, 9], 3: [6, 7, 8, 9, 12]}[level])
            mult = rng.sample([k * i for i in range(1, 13)], n // 2)
            others = rng.sample([v for v in range(2, k * 12) if v % k], n - len(mult))
            items = [{"label": str(v)} for v in mult + others]
            rule = f"Toque nos múltiplos de {k}"
            extra = {"k": k}
        elif mode == "maior_metade":
            qmax = 8 if level < 3 else 12
            pool = sorted({Fraction(p, q) for q in range(2, qmax + 1) for p in range(1, q) if Fraction(p, q) != HALF})
            big = [f for f in pool if f > HALF]
            small = [f for f in pool if f < HALF]
            chosen = rng.sample(big, n // 2) + rng.sample(small, n - n // 2)
            items = [{"label": frac_label(f)} for f in chosen]
            rule = "Toque nas frações maiores que 1/2"
            extra = {}
        elif mode == "verbos":
            verbs = [w for w, c in banks.WORD_CLASSES.items() if c == "verbo"]
            rest = [w for w, c in banks.WORD_CLASSES.items() if c != "verbo"]
            chosen = rng.sample(verbs, min(len(verbs), n // 2)) + rng.sample(rest, n - min(len(verbs), n // 2))
            items = [{"label": w} for w in chosen]
            rule = "Toque nos verbos"
            extra = {}
        elif mode == "grafia":
            pairs = rng.sample(banks.SPELLING, min(n, len(banks.SPELLING)))
            items = [{"label": right if i % 2 == 0 else wrong} for i, (right, wrong) in enumerate(pairs)]
            rule = "Toque nas palavras escritas corretamente"
            extra = {}
        else:
            raise ValueError(mode)
        rng.shuffle(items)
        params = {"mode": mode, "rule": rule, "duration_s": duration, **extra,
                  "items": [{"id": f"i{i}", **it} for i, it in enumerate(items)]}
        for it in params["items"]:
            it["correct"] = self._predicate(params, it["label"])
        return params

    def _predicate(self, p: dict[str, Any], label: str) -> bool:
        mode = p["mode"]
        if mode == "multiplos":
            return int(label) % p["k"] == 0
        if mode == "maior_metade":
            return parse_label(label) > HALF
        if mode == "verbos":
            return banks.WORD_CLASSES[label] == "verbo"
        if mode == "grafia":
            return label in {right for right, _ in banks.SPELLING}
        raise ValueError(mode)

    def validate(self, p: dict[str, Any]) -> list[str]:
        problems = []
        labels = [it["label"] for it in p["items"]]
        if len(set(labels)) != len(labels):
            problems.append("itens repetidos")
        for it in p["items"]:
            if p["mode"] in ("verbos",) and it["label"] not in banks.WORD_CLASSES:
                problems.append(f"{it['label']} não está no banco curado")
                continue
            if p["mode"] == "grafia" and it["label"] not in {w for pair in banks.SPELLING for w in pair}:
                problems.append(f"{it['label']} não está no banco curado")
                continue
            if self._predicate(p, it["label"]) != it["correct"]:
                problems.append(f"gabarito errado para {it['label']}")
        right = sum(it["correct"] for it in p["items"])
        if right < 3 or len(p["items"]) - right < 3:
            problems.append("precisa de pelo menos 3 itens certos e 3 errados")
        if not 10 <= p["duration_s"] <= 60:
            problems.append("duração fora de 10..60 s")
        return problems

    def public(self, p: dict[str, Any], rng: random.Random) -> dict[str, Any]:
        return {"rule": p["rule"], "duration_s": p["duration_s"],
                "items": [{"id": it["id"], "label": it["label"]} for it in p["items"]]}

    def score(self, p, public, submission) -> GameResult:
        tapped = set(submission.get("tapped", []))
        correct_ids = {it["id"] for it in p["items"] if it["correct"]}
        hits = len(tapped & correct_ids)
        wrong = len(tapped - correct_ids)
        items = [{"id": it["id"], "label": it["label"], "should_tap": it["correct"], "tapped": it["id"] in tapped}
                 for it in p["items"]]
        # toque errado tira meio ponto: o jogo pune o "chute em tudo" sem frustrar quem erra um ou outro
        return GameResult(clamp01((hits - WRONG_TAP_PENALTY * wrong) / len(correct_ids)), items,
                          f"{hits} acertos e {wrong} toques errados de {len(correct_ids)} possíveis")

    def simulate(self, p, public, skill, rng):
        tapped = [it["id"] for it in p["items"]
                  if (it["correct"] and rng.random() < skill) or (not it["correct"] and rng.random() < (1 - skill) / 2)]
        return {"tapped": tapped}


# --- pares de memória (Português) ------------------------------------------------


class MemoryPairsLP:
    id = "pares_memoria"  # mesmo modelo de jogo, modo com banco curado
    title = "Pares de memória"
    mechanic = "Vire duas cartas por vez e ligue cada exemplo ao nome da figura de linguagem."
    modes = {"figuras": "figura de linguagem e exemplo"}

    def generate(self, mode: str, level: int, rng: random.Random) -> dict[str, Any]:
        names = rng.sample(sorted(banks.FIGURES), 4)
        pairs = [{"a": rng.choice(banks.FIGURES[name]), "b": name} for name in names]
        return {"mode": mode, "pairs": [{"id": f"p{i}", **pr} for i, pr in enumerate(pairs)]}

    def validate(self, p: dict[str, Any]) -> list[str]:
        problems = []
        names = [pr["b"] for pr in p["pairs"]]
        if len(set(names)) != len(names):
            problems.append("duas cartas com o mesmo nome de figura (combinação ambígua)")
        for pr in p["pairs"]:
            if pr["a"] not in banks.FIGURES.get(pr["b"], []):
                problems.append(f"exemplo não confere com {pr['b']}")
        return problems

    def public(self, p, rng):
        return memory_public(p, rng)

    def score(self, p, public, submission):
        return memory_score(p, public, submission)

    def simulate(self, p, public, skill, rng):
        return memory_simulate(p, public, skill, rng)


# --- palavra secreta ---------------------------------------------------------------


def _letters(word: str) -> list[str]:
    return list(unicodedata.normalize("NFC", word.lower()))


def word_feedback(secret: str, guess: str) -> list[str]:
    """Para cada letra: certo (lugar certo), presente (em outro lugar) ou ausente. Acentos contam."""
    s, g = _letters(secret), _letters(guess)
    result = ["ausente"] * len(g)
    remaining: dict[str, int] = {}
    for i, (a, b) in enumerate(zip(s, g)):
        if a == b:
            result[i] = "certo"
        else:
            remaining[a] = remaining.get(a, 0) + 1
    for i, b in enumerate(g):
        if result[i] != "certo" and remaining.get(b, 0) > 0:
            result[i] = "presente"
            remaining[b] -= 1
    return result


class SecretWord:
    """Mecânica de adivinhação com dicas por cor (acerto de lugar, letra presente, ausente)."""

    id = "palavra_secreta"
    title = "Palavra secreta"
    mechanic = "Descubra a palavra pela dica. As cores mostram letras no lugar certo ou em outro lugar. Acentos e ç contam!"
    modes = {"ortografia": "ortografia"}

    def generate(self, mode: str, level: int, rng: random.Random) -> dict[str, Any]:
        word = rng.choice(sorted(banks.SECRET_WORDS))
        return {"mode": mode, "word": word, "hint": banks.SECRET_WORDS[word], "max_attempts": 7 - level}

    def validate(self, p: dict[str, Any]) -> list[str]:
        problems = []
        if p["word"] not in banks.SECRET_WORDS:
            problems.append("palavra fora do banco curado")
        if not 4 <= len(p["word"]) <= 9 or not p["word"].isalpha():
            problems.append("palavra precisa ter de 4 a 9 letras")
        if not 3 <= p["max_attempts"] <= 8:
            problems.append("tentativas fora de 3..8")
        return problems

    def public(self, p: dict[str, Any], rng: random.Random) -> dict[str, Any]:
        return {"length": len(_letters(p["word"])), "hint": p["hint"], "max_attempts": p["max_attempts"]}

    def check_guess(self, p: dict[str, Any], guess: str) -> list[str]:
        guess = unicodedata.normalize("NFC", guess.strip().lower())
        if len(_letters(guess)) != len(_letters(p["word"])) or not guess.isalpha():
            raise ValueError(f"a palavra tem {len(_letters(p['word']))} letras")
        return word_feedback(p["word"], guess)

    def score(self, p, public, submission) -> GameResult:
        guesses = submission.get("guesses", [])[: p["max_attempts"]]
        word = unicodedata.normalize("NFC", p["word"])
        if word in guesses:
            k = guesses.index(word)
            return GameResult(max(0.5, 1 - 0.1 * k), [{"guesses": guesses}], f"Descobriu “{p['word']}” na {k + 1}ª tentativa")
        return GameResult(0.0, [{"guesses": guesses}], f"A palavra era “{p['word']}”")

    def simulate(self, p, public, skill, rng):
        guesses = []
        others = [w for w in banks.SECRET_WORDS if len(w) == len(p["word"]) and w != p["word"]] or ["x" * len(p["word"])]
        while len(guesses) < p["max_attempts"]:
            if rng.random() < skill * 0.8:
                guesses.append(p["word"])
                break
            guesses.append(rng.choice(others))
        return {"guesses": guesses}
