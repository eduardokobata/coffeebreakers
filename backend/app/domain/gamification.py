"""Gamificação (candidatos do design: XP, níveis, barra de habilidades estilo RPG).

O XP recompensa esforço e acerto, mas não entra no domínio: o domínio vem só do BKT.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

XP_CORRECT = 10
XP_EFFORT = 3  # errar também conta como prática
XP_NODE_COMPLETED = 50
XP_PER_LEVEL = 250

# Barra de habilidade por capítulo: 10 estágios de uma trilha que vira floresta.
RANK_TITLES = (
    "Semente", "Broto", "Muda", "Ramo", "Árvore jovem",
    "Árvore", "Árvore frondosa", "Bosque", "Floresta", "Floresta antiga",
)


@dataclass(frozen=True)
class PlayerLevel:
    level: int
    xp_in_level: int
    xp_to_next: int


@dataclass(frozen=True)
class ChapterRank:
    level: int  # 1..10
    title: str
    progress: float  # 0..1 dentro do estágio


def xp_for_answer(correct: bool, newly_completed: int = 0) -> int:
    return (XP_CORRECT if correct else XP_EFFORT) + XP_NODE_COMPLETED * newly_completed


def player_level(xp: int) -> PlayerLevel:
    xp = max(0, xp)
    return PlayerLevel(1 + xp // XP_PER_LEVEL, xp % XP_PER_LEVEL, XP_PER_LEVEL - xp % XP_PER_LEVEL)


def chapter_rank(mastery: float) -> ChapterRank:
    scaled = max(0.0, min(0.9999, mastery)) * len(RANK_TITLES)
    idx = int(scaled)
    return ChapterRank(idx + 1, RANK_TITLES[idx], round(scaled - idx, 4))


# --- sequência diária ------------------------------------------------------------

def compute_streak(active_days: set[date], today: date) -> int:
    """Dias seguidos com atividade, terminando hoje (ou ontem, se ainda não estudou hoje)."""
    day = today if today in active_days else today - timedelta(days=1)
    streak = 0
    while day in active_days:
        streak += 1
        day -= timedelta(days=1)
    return streak


# --- conquistas e desbloqueios ----------------------------------------------------

@dataclass(frozen=True)
class Stats:
    answers: int = 0
    nodes_completed: int = 0
    reviews_completed: int = 0
    games_finished: int = 0
    streak: int = 0
    level: int = 1
    placement_done: bool = False


@dataclass(frozen=True)
class Badge:
    id: str
    title: str
    description: str
    icon: str
    metric: str  # campo de Stats
    goal: int


BADGES: tuple[Badge, ...] = (
    Badge("primeiro_passo", "Primeiro passo", "Respondeu a primeira questão.", "👣", "answers", 1),
    Badge("trilha_montada", "Trilha montada", "Concluiu o teste de nivelamento.", "🗺️", "placement_done", 1),
    Badge("detetive", "Detetive das bases", "Completou uma seção de revisão.", "🔎", "reviews_completed", 1),
    Badge("cinco_nos", "Cinco habilidades", "Concluiu 5 habilidades.", "⭐", "nodes_completed", 5),
    Badge("dez_nos", "Dez habilidades", "Concluiu 10 habilidades.", "🌟", "nodes_completed", 10),
    Badge("jogador", "Hora do jogo", "Terminou o primeiro minijogo.", "🎮", "games_finished", 1),
    Badge("sequencia_3", "Três dias seguidos", "Estudou 3 dias seguidos.", "🔥", "streak", 3),
    Badge("sequencia_7", "Uma semana seguida", "Estudou 7 dias seguidos.", "🏅", "streak", 7),
    Badge("nivel_3", "Nível 3", "Chegou ao nível 3.", "🚀", "level", 3),
)

# Avatares (desbloqueios cosméticos): cada um exige uma conquista; o primeiro é livre.
AVATARS: tuple[tuple[str, str | None], ...] = (
    ("🌱", None), ("🦉", "detetive"), ("🐢", "jogador"), ("🦊", "sequencia_3"),
    ("🐬", "cinco_nos"), ("🦁", "nivel_3"), ("🐉", "dez_nos"),
)


def badge_progress(stats: Stats) -> list[dict]:
    out = []
    for b in BADGES:
        value = int(getattr(stats, b.metric))
        out.append({"id": b.id, "title": b.title, "description": b.description, "icon": b.icon,
                    "goal": b.goal, "value": min(value, b.goal), "earned": value >= b.goal})
    return out


def earned_badges(stats: Stats) -> set[str]:
    return {b["id"] for b in badge_progress(stats) if b["earned"]}


def unlocked_avatars(badges: set[str]) -> list[str]:
    return [icon for icon, need in AVATARS if need is None or need in badges]


# --- limites de uso (ganchos; desligados na PoC) -----------------------------------

ACTIVITY_GAP_CAP_MIN = 5  # intervalo maior que isso não conta como tempo de uso


def active_minutes(timestamps: list[datetime]) -> float:
    """Estimativa de minutos de uso: soma dos intervalos entre eventos, cada um limitado a 5 min."""
    ts = sorted(timestamps)
    total = 1.0 if ts else 0.0
    for a, b in zip(ts, ts[1:]):
        total += min((b - a).total_seconds() / 60, ACTIVITY_GAP_CAP_MIN)
    return total


@dataclass(frozen=True)
class LimitsStatus:
    enabled: bool
    daily_cap_min: int
    break_every_min: int
    minutes_today: float
    cap_reached: bool
    break_due: bool


def limits_status(daily_cap_min: int, break_every_min: int, minutes_today: float, minutes_since_break: float) -> LimitsStatus:
    """0 desliga o limite. Lembretes de pausa e teto diário existem como ganchos para menores (ECA Digital)."""
    return LimitsStatus(
        enabled=bool(daily_cap_min or break_every_min),
        daily_cap_min=daily_cap_min,
        break_every_min=break_every_min,
        minutes_today=round(minutes_today, 1),
        cap_reached=bool(daily_cap_min) and minutes_today >= daily_cap_min,
        break_due=bool(break_every_min) and minutes_since_break >= break_every_min,
    )
