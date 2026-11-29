"""Fatos dos relatórios, calculados só a partir dos dados do aluno.

O redator de relatórios (LLM ou template) recebe apenas estes fatos; o
validador (report_validator) confere que o texto não inventa nada além deles.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from app.domain.graph import KnowledgeGraph
from app.domain.node_state import NodeEvaluation, is_completed

RECENT_WINDOW_DAYS = 7
# Uma tendência só aparece depois de uma quantidade mínima de dados (a definir no piloto).
MIN_TREND_ANSWERS = 5
STABLE_TREND_PP = 3


@dataclass(frozen=True)
class ChapterFact:
    chapter_id: str
    title: str
    discipline: str
    mastery_pct: int
    completed: int
    total: int


@dataclass(frozen=True)
class GapFact:
    node_id: str
    title: str
    chapter_title: str
    origin_node_id: str
    origin_title: str


@dataclass(frozen=True)
class TrendFact:
    chapter_id: str
    chapter_title: str
    delta_pp: int  # pontos percentuais

    @property
    def direction(self) -> str:
        if abs(self.delta_pp) < STABLE_TREND_PP:
            return "estavel"
        return "subiu" if self.delta_pp > 0 else "caiu"


@dataclass(frozen=True)
class ReportFacts:
    student_name: str
    as_of: date
    days_since_last_activity: int | None
    answers_recent: int
    correct_recent: int
    chapters: list[ChapterFact]
    gaps: list[GapFact]
    trends: list[TrendFact]
    strongest: ChapterFact | None
    needs_attention: ChapterFact | None
    level: int = 1
    xp: int = 0
    window_days: int = RECENT_WINDOW_DAYS
    extra_numbers: tuple[int, ...] = field(default_factory=tuple)


def _pct(x: float) -> int:
    return int(round(x * 100))


def chapter_mastery(
    graph: KnowledgeGraph,
    masteries: Mapping[str, float],
    evaluations: Mapping[str, NodeEvaluation],
) -> list[ChapterFact]:
    out = []
    for discipline in graph.disciplines():
        for ch in graph.chapters_in(discipline):
            nodes = graph.nodes_in_chapter(ch.id)
            if not nodes:
                continue
            avg = sum(masteries.get(n, 0.0) for n in nodes) / len(nodes)
            done = sum(1 for n in nodes if n in evaluations and is_completed(evaluations[n].state))
            out.append(ChapterFact(ch.id, ch.title, discipline, _pct(avg), done, len(nodes)))
    return out


def build_facts(
    *,
    student_name: str,
    graph: KnowledgeGraph,
    masteries: Mapping[str, float],
    evaluations: Mapping[str, NodeEvaluation],
    answers: Sequence[tuple[datetime, Sequence[str], bool]],
    gaps: Sequence[tuple[str, str]],
    chapter_history: Mapping[str, Sequence[tuple[date, float]]],
    as_of: datetime,
    xp: int = 0,
    level: int = 1,
) -> ReportFacts:
    """
    answers: (quando, nós marcados, acertou) — histórico de respostas.
    gaps: (nó da lacuna, nó de origem) encontrados pelo diagnóstico e ainda abertos.
    chapter_history: instantâneos de domínio por capítulo (data, 0..1).
    """
    chapters = chapter_mastery(graph, masteries, evaluations)
    window_start = as_of - timedelta(days=RECENT_WINDOW_DAYS)
    recent = [a for a in answers if a[0] >= window_start]
    last = max((a[0] for a in answers), default=None)
    days_since = (as_of.date() - last.date()).days if last else None

    gap_facts = []
    seen = set()
    for gap_node, origin in gaps:
        if gap_node in seen or gap_node not in graph.nodes:
            continue
        seen.add(gap_node)
        gap_facts.append(
            GapFact(
                gap_node,
                graph.nodes[gap_node].title,
                graph.chapter_of(gap_node).title,
                origin,
                graph.nodes[origin].title if origin in graph.nodes else origin,
            )
        )

    recent_by_chapter: dict[str, int] = {}
    for _, nodes, _ in recent:
        for ch_id in {graph.chapter_of(n).id for n in nodes if n in graph.nodes}:
            recent_by_chapter[ch_id] = recent_by_chapter.get(ch_id, 0) + 1

    trends = []
    current = {c.chapter_id: c for c in chapters}
    for ch_id, history in chapter_history.items():
        if ch_id not in current or recent_by_chapter.get(ch_id, 0) < MIN_TREND_ANSWERS:
            continue
        old = [h for h in history if h[0] <= window_start.date()]
        if not old:
            continue
        baseline = max(old, key=lambda h: h[0])[1]
        trends.append(
            TrendFact(ch_id, current[ch_id].title, current[ch_id].mastery_pct - _pct(baseline))
        )

    studied = [c for c in chapters if c.mastery_pct > 0]
    strongest = max(studied, key=lambda c: c.mastery_pct, default=None)
    weakest = min(studied, key=lambda c: c.mastery_pct, default=None)
    needs_attention = weakest if weakest and weakest is not strongest and weakest.mastery_pct < 50 else None

    return ReportFacts(
        student_name=student_name,
        as_of=as_of.date(),
        days_since_last_activity=days_since,
        answers_recent=len(recent),
        correct_recent=sum(1 for a in recent if a[2]),
        chapters=chapters,
        gaps=gap_facts,
        trends=trends,
        strongest=strongest,
        needs_attention=needs_attention,
        xp=xp,
        level=level,
    )
