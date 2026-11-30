"""Gamificação: Chispas, níveis, conquistas, skins do Marcobô e barra de habilidades estilo RPG.

As Chispas (no código, ``xp``) recompensam esforço e acerto, mas não entram no domínio: o
domínio vem só do BKT. Elas sobem o nível do aluno e liberam as skins da foto de perfil.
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
    correct: int = 0  # acertos fora do nivelamento
    homework_answers: int = 0  # respostas dadas em tarefas de casa
    chispas: int = 0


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
    # Degraus seguintes: mais prática, mais acertos, tarefas, jogos, constância e Chispas.
    Badge("cinquenta_questoes", "Cinquenta questões", "Respondeu 50 questões.", "📝", "answers", 50),
    Badge("duzentas_questoes", "Duzentas questões", "Respondeu 200 questões.", "📚", "answers", 200),
    Badge("dez_acertos", "Dez acertos", "Acertou 10 questões.", "🎯", "correct", 10),
    Badge("cem_acertos", "Cem acertos", "Acertou 100 questões.", "🏹", "correct", 100),
    Badge("primeira_tarefa", "Tarefa entregue", "Respondeu a primeira questão de uma tarefa de casa.", "📮", "homework_answers", 1),
    Badge("tarefeiro", "Em dia com as tarefas", "Respondeu 20 questões de tarefas de casa.", "🗂️", "homework_answers", 20),
    Badge("vinte_nos", "Vinte habilidades", "Concluiu 20 habilidades.", "🌠", "nodes_completed", 20),
    Badge("detetive_experiente", "Detetive experiente", "Completou 3 seções de revisão.", "🕵️", "reviews_completed", 3),
    Badge("jogador_frequente", "Jogador frequente", "Terminou 10 minijogos.", "🕹️", "games_finished", 10),
    Badge("sequencia_14", "Duas semanas seguidas", "Estudou 14 dias seguidos.", "🏆", "streak", 14),
    Badge("nivel_5", "Nível 5", "Chegou ao nível 5.", "🛰️", "level", 5),
    Badge("nivel_10", "Nível 10", "Chegou ao nível 10.", "🌌", "level", 10),
    Badge("mil_chispas", "Mil Chispas", "Juntou 1.000 Chispas.", "✨", "chispas", 1000),
)

# --- skins do Marcobô (foto de perfil) ----------------------------------------------
# A foto de perfil do aluno é sempre o Marcobô com uma skin, na versão padrão ("p") ou
# feminina ("f"). A única forma de liberar skins é juntar Chispas (estudar, fazer
# tarefas, jogar): o limiar é o total de Chispas acumulado.


@dataclass(frozen=True)
class Skin:
    id: str
    name: str
    chispas: int  # total de Chispas que libera a skin


SKINS: tuple[Skin, ...] = (
    Skin("classico", "Marcobô Clássico", 0),
    Skin("explorador", "Marcobô Explorador", 150),
    Skin("cientista", "Marcobô Cientista", 400),
    Skin("astronauta", "Marcobô Astronauta", 750),
    Skin("karateca", "Marcobô Karateca", 1250),
    Skin("gamer", "Marcobô Gamer", 1750),
    Skin("detetive", "Marcobô Detetive", 2500),
    Skin("musico", "Marcobô Músico", 3250),
)
VARIANTS = {"p": "versão padrão", "f": "versão feminina"}
DEFAULT_AVATAR = "classico-p"


def parse_avatar(value: str) -> tuple[Skin, str] | None:
    """'astronauta-f' -> (Skin astronauta, 'f'). Qualquer outra coisa (emoji, URL, arquivo) -> None."""
    skin_id, _, variant = value.partition("-")
    skin = next((s for s in SKINS if s.id == skin_id), None)
    return (skin, variant) if skin and variant in VARIANTS else None


def skin_unlocked(skin: Skin, chispas: int) -> bool:
    return chispas >= skin.chispas


def demo_avatar(student_id: str, chispas: int) -> str:
    """Skin escolhida por um aluno sintético do seed: sempre uma já liberada pelas Chispas dele,
    fixa por aluno (mesmo id, mesma foto), para a turma não ficar toda igual."""
    unlocked = [s for s in SKINS if skin_unlocked(s, chispas)]
    unlocked = unlocked[1:] or unlocked  # quem já liberou outras skins costuma trocar a clássica
    seed = sum(ord(c) * (i + 1) for i, c in enumerate(student_id))
    return f"{unlocked[seed % len(unlocked)].id}-{'pf'[seed // 7 % 2]}"


def level_for_chispas(chispas: int) -> int:
    return player_level(chispas).level


def badge_progress(stats: Stats) -> list[dict]:
    out = []
    for b in BADGES:
        value = int(getattr(stats, b.metric))
        out.append({"id": b.id, "title": b.title, "description": b.description, "icon": b.icon,
                    "goal": b.goal, "value": min(value, b.goal), "earned": value >= b.goal})
    return out


def earned_badges(stats: Stats) -> set[str]:
    return {b["id"] for b in badge_progress(stats) if b["earned"]}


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
