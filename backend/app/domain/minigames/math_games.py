"""Minijogos de Matemática: reta numérica, pares de memória (frações) e balança."""

import random
from fractions import Fraction
from typing import Any

from app.domain.minigames.base import GameResult, clamp01


def frac_label(f: Fraction) -> str:
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def decimal_label(f: Fraction) -> str | None:
    """Decimal finito com vírgula (ou None se a fração não tem decimal finito curto)."""
    for places in range(0, 4):
        scaled = f * 10**places
        if scaled.denominator == 1:
            text = f"{abs(scaled.numerator) / 10**places:.{places}f}".replace(".", ",")
            return ("−" if f < 0 else "") + text
    return None


def parse_label(label: str) -> Fraction:
    t = label.replace("−", "-").replace(",", ".")
    if "/" in t:
        n, d = t.split("/")
        return Fraction(int(n), int(d))
    return Fraction(t)


# --- reta numérica ---------------------------------------------------------------


class NumberLine:
    """Mecânica de precisão: soltar cada número no ponto certo de uma reta."""

    id = "reta_numerica"
    title = "Reta numérica"
    mechanic = "Arraste ou toque para colocar cada número no lugar certo da reta. Quanto mais perto, mais pontos."
    modes = {"fracoes": "frações e decimais", "decimais": "números decimais", "inteiros": "números inteiros"}

    def generate(self, mode: str, level: int, rng: random.Random) -> dict[str, Any]:
        n_items = 3 + min(level, 2)
        if mode == "inteiros":
            lo, hi = (-10, 10)
            tol = 0.04 if level < 3 else 0.03
            min_gap = 2 * tol * (hi - lo)  # posições mais próximas que isso ficariam ambíguas
            values: list[int] = []
            for v in rng.sample([v for v in range(lo, hi + 1) if v != 0], hi - lo):
                if all(abs(v - u) >= min_gap for u in values):
                    values.append(v)
                if len(values) == n_items:
                    break
            items = [{"value": str(v), "label": frac_label(Fraction(v)).replace("-", "−")} for v in values]
            return {"mode": mode, "min": str(lo), "max": str(hi), "tolerance": tol, "items": self._ids(items)}
        if mode == "decimais":
            step = 10 if level == 1 else 100
            pool = [Fraction(k, step) for k in range(1, step)]
        else:
            dens = {1: [2, 4], 2: [3, 4, 5, 8], 3: [2, 3, 4, 5, 6]}[level]
            top = 2 if level == 3 else 1
            pool = sorted({Fraction(n, d) for d in dens for n in range(1, d * top) if Fraction(n, d) != 1})
        tol = 0.05 if level == 1 else 0.04
        span = Fraction(2 if mode == "fracoes" and level == 3 else 1)
        chosen: list[Fraction] = []
        for f in rng.sample(pool, len(pool)):
            if all(abs(f - c) >= 2 * tol * span + Fraction(1, 100) for c in chosen):
                chosen.append(f)
            if len(chosen) == n_items:
                break
        items = []
        for f in chosen:
            dec = decimal_label(f)
            use_decimal = mode == "decimais" or (level >= 2 and dec is not None and rng.random() < 0.5)
            items.append({"value": frac_label(f), "label": dec if use_decimal and dec else frac_label(f)})
        return {"mode": mode, "min": "0", "max": str(span), "tolerance": tol, "items": self._ids(items)}

    @staticmethod
    def _ids(items: list[dict]) -> list[dict]:
        return [{"id": f"i{k}", **it} for k, it in enumerate(items)]

    def validate(self, p: dict[str, Any]) -> list[str]:
        problems = []
        lo, hi = parse_label(p["min"]), parse_label(p["max"])
        if lo >= hi:
            problems.append("intervalo vazio")
        if not 0 < p["tolerance"] <= 0.1:
            problems.append("tolerância fora de (0; 0,1]")
        if not 3 <= len(p["items"]) <= 6:
            problems.append("a reta precisa de 3 a 6 números")
        values = []
        for it in p["items"]:
            v = parse_label(it["value"])
            if parse_label(it["label"]) != v:
                problems.append(f"rótulo {it['label']} não vale {it['value']}")
            if not lo <= v <= hi:
                problems.append(f"{it['label']} fora da reta")
            values.append(v)
        min_gap = 2 * Fraction(p["tolerance"]).limit_denominator(1000) * (hi - lo)
        for i, a in enumerate(values):
            for b in values[i + 1:]:
                if abs(a - b) < min_gap:
                    problems.append("dois números próximos demais (posição ambígua)")
        if len({it["id"] for it in p["items"]}) != len(p["items"]):
            problems.append("ids repetidos")
        return problems

    def public(self, p: dict[str, Any], rng: random.Random) -> dict[str, Any]:
        items = [{"id": it["id"], "label": it["label"]} for it in p["items"]]
        rng.shuffle(items)
        lo, hi = float(parse_label(p["min"])), float(parse_label(p["max"]))
        ticks = [lo, (lo + hi) / 2, hi]
        return {"min": lo, "max": hi, "items": items, "tolerance": p["tolerance"],
                "ticks": [{"at": t, "label": decimal_label(Fraction(t).limit_denominator(100)) or str(t)} for t in ticks]}

    def score(self, p: dict[str, Any], public: dict[str, Any], submission: dict[str, Any]) -> GameResult:
        positions = submission.get("positions", {})
        lo, hi = float(parse_label(p["min"])), float(parse_label(p["max"]))
        tol = p["tolerance"] * (hi - lo)
        items = []
        for it in p["items"]:
            value = float(parse_label(it["value"]))
            pos = positions.get(it["id"])
            ok = isinstance(pos, (int, float)) and abs(pos - value) <= tol
            items.append({"id": it["id"], "label": it["label"], "expected": value, "given": pos, "correct": ok})
        hits = sum(i["correct"] for i in items)
        return GameResult(hits / len(items), items, f"{hits} de {len(items)} no lugar certo")

    def simulate(self, p, public, skill, rng):
        lo, hi = float(parse_label(p["min"])), float(parse_label(p["max"]))
        out = {}
        for it in p["items"]:
            v = float(parse_label(it["value"]))
            noise = (hi - lo) * (0.02 if rng.random() < skill else 0.2)
            out[it["id"]] = min(hi, max(lo, v + rng.uniform(-noise, noise)))
        return {"positions": out}


# --- pares de memória -------------------------------------------------------------


class MemoryPairsMath:
    """Mecânica de memória: virar cartas e achar os pares que valem o mesmo."""

    id = "pares_memoria"
    title = "Pares de memória"
    mechanic = "Vire duas cartas por vez e encontre os pares que combinam. Quanto menos jogadas, melhor o placar."
    modes = {"fracao_decimal": "fração e decimal", "equivalentes": "frações equivalentes"}

    def generate(self, mode: str, level: int, rng: random.Random) -> dict[str, Any]:
        n = 3 + level
        pairs, used = [], set()
        dens = {1: [2, 4, 5, 10], 2: [2, 4, 5, 8, 10], 3: [4, 5, 8, 20, 25]}[level]
        while len(pairs) < n:
            if mode == "fracao_decimal":
                d = rng.choice(dens)
                f = Fraction(rng.randint(1, d - 1), d)
                a, b = frac_label(f), decimal_label(f)
            else:
                q = rng.randint(2, 6 + level)
                f = Fraction(rng.randint(1, q - 1), q)
                k = rng.randint(2, 3 + level)
                a, b = frac_label(f), f"{f.numerator * k}/{f.denominator * k}"
            if f in used:
                continue
            used.add(f)
            pairs.append({"a": a, "b": b})
        return {"mode": mode, "pairs": [{"id": f"p{i}", **pr} for i, pr in enumerate(pairs)]}

    def validate(self, p: dict[str, Any]) -> list[str]:
        problems = []
        values = []
        for pr in p["pairs"]:
            va, vb = parse_label(pr["a"]), parse_label(pr["b"])
            if va != vb:
                problems.append(f"{pr['a']} e {pr['b']} não são iguais")
            values.append(va)
        if len(set(values)) != len(values):
            problems.append("dois pares com o mesmo valor (combinação ambígua)")
        texts = [t for pr in p["pairs"] for t in (pr["a"], pr["b"])]
        if len(set(texts)) != len(texts):
            problems.append("cartas com texto repetido")
        if not 3 <= len(p["pairs"]) <= 8:
            problems.append("o jogo precisa de 3 a 8 pares")
        return problems

    def public(self, p: dict[str, Any], rng: random.Random) -> dict[str, Any]:
        return memory_public(p, rng)

    def score(self, p, public, submission) -> GameResult:
        return memory_score(p, public, submission)

    def simulate(self, p, public, skill, rng):
        return memory_simulate(p, public, skill, rng)


def memory_public(p: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    keys = {pr["id"]: f"k{rng.randrange(16**6):06x}" for pr in p["pairs"]}
    cards = [{"id": f"{pr['id']}{side}", "text": pr[side], "pair": keys[pr["id"]]} for pr in p["pairs"] for side in "ab"]
    rng.shuffle(cards)
    return {"cards": cards, "pairs": len(p["pairs"])}


def memory_score(p: dict[str, Any], public: dict[str, Any], submission: dict[str, Any]) -> GameResult:
    valid_keys = {c["pair"] for c in public["cards"]}
    matched = set(submission.get("matched", [])) & valid_keys
    n = len(p["pairs"])
    flips = max(int(submission.get("flips", 0)), 2 * len(matched), 1)
    efficiency = min(1.0, 2 * n / flips)
    score = clamp01(len(matched) / n * (0.6 + 0.4 * efficiency))
    return GameResult(round(score, 4), [{"pairs_found": len(matched), "pairs": n, "flips": flips}],
                      f"{len(matched)} de {n} pares em {flips} viradas")


def memory_simulate(p, public, skill, rng):
    n = len(p["pairs"])
    found = n if rng.random() < 0.4 + 0.6 * skill else rng.randint(n // 2, n)
    keys = sorted({c["pair"] for c in public["cards"]})[:found]
    return {"matched": keys, "flips": int(2 * n / max(0.3, skill)) + rng.randint(0, 4)}


# --- balança ----------------------------------------------------------------------


class Balance:
    """Mecânica de quebra-cabeça: descobrir quanto pesa a caixa para equilibrar a balança."""

    id = "balanca"
    title = "Balança equilibrada"
    mechanic = "Cada caixa misteriosa pesa x. Escolha o valor de x que deixa a balança equilibrada."
    modes = {"equacao": "equação do 1º grau", "variavel": "valor da incógnita"}

    def generate(self, mode: str, level: int, rng: random.Random) -> dict[str, Any]:
        if mode == "variavel" or level == 1:
            a, x, b = 1, rng.randint(1, 9), rng.randint(1, 9)
        elif level == 2:
            a, x, b = rng.randint(2, 4), rng.randint(1, 10), rng.randint(0, 12)
        else:
            a, x, b = rng.randint(2, 6), rng.randint(2, 12), rng.randint(1, 20)
        return {"mode": mode, "a": a, "b": b, "c": a * x + b, "x": x, "max_attempts": 5}

    def validate(self, p: dict[str, Any]) -> list[str]:
        problems = []
        if not all(isinstance(p[k], int) for k in ("a", "b", "c", "x")):
            problems.append("coeficientes precisam ser inteiros")
            return problems
        if p["a"] < 1 or p["b"] < 0:
            problems.append("coeficientes fora do intervalo")
        if not 1 <= p["x"] <= 20:
            problems.append("solução fora de 1..20")
        if p["a"] * p["x"] + p["b"] != p["c"]:
            problems.append("a balança não equilibra com a solução registrada")
        if Fraction(p["c"] - p["b"], p["a"]).denominator != 1:
            problems.append("solução não inteira")
        return problems

    def public(self, p: dict[str, Any], rng: random.Random) -> dict[str, Any]:
        return {"a": p["a"], "b": p["b"], "c": p["c"], "max_attempts": p["max_attempts"]}

    def score(self, p, public, submission) -> GameResult:
        attempts = [a for a in submission.get("attempts", []) if isinstance(a, int)][: p["max_attempts"]]
        items = [{"x": a, "left": p["a"] * a + p["b"], "right": p["c"], "correct": a == p["x"]} for a in attempts]
        if p["x"] in attempts:
            k = attempts.index(p["x"])
            return GameResult(max(0.4, 1 - 0.15 * k), items, f"Equilibrou na {k + 1}ª tentativa: x = {p['x']}")
        return GameResult(0.0, items, f"Não equilibrou desta vez. O valor era x = {p['x']}")

    def simulate(self, p, public, skill, rng):
        attempts = []
        while len(attempts) < p["max_attempts"]:
            if rng.random() < skill:
                attempts.append(p["x"])
                break
            attempts.append(max(1, p["x"] + rng.choice([-2, -1, 1, 2])))
        return {"attempts": attempts}
