"""Histórico sintético coerente com as regras reais.

Cada aluno simulado tem uma "habilidade verdadeira" por disciplina (e nós fracos).
A simulação faz o nivelamento, estuda por ~3 semanas usando o seletor real, erra,
passa pelo diagnóstico real e atualiza o BKT pelos mesmos serviços da API.
"""

import random
import zlib
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import diagnostico
from app.domain.gamification import demo_avatar
from app.domain.placement import Placement, PlacementConfig
from app.domain.selector import QuestionCandidate, choose_question, next_node_to_study, target_difficulty
from app.models import AnswerEvent, PlacementSession, Question, StudentProfile
from app.models.base import utcnow
from app.domain.minigames import find_game
from app.models import MinigameSession, MinigameVariant
from app.services import gamification_service, graph_service, learning, minigame_service

SIM_DAYS = 21


class StudentSim:
    def __init__(self, db: Session, student_id: str, ability: tuple[float, float], weak: tuple[str, ...],
                 questions_by_node: dict[str, list[Question]]):
        self.db = db
        self.sid = student_id
        self.profile = db.get(StudentProfile, student_id)
        self.ability = {"matematica": ability[0], "lingua_portuguesa": ability[1]}
        self.weak = set(weak)
        self.qbn = questions_by_node
        self.rng = random.Random(zlib.crc32(student_id.encode()))
        self.lg = graph_service.load(db)
        self.seen: dict[str, int] = {}
        self.xp = 0

    # --- modelo de "aluno verdadeiro" ------------------------------------
    def p_correct(self, node_id: str, difficulty: int) -> float:
        graph = self.lg.graph
        skill = self.ability[graph.discipline_of(node_id)]
        if node_id in self.weak:
            skill *= 0.45
        skill -= 0.08 * max(0, graph.nodes[node_id].grade - self.profile.grade)
        p = 0.15 + 0.8 * skill - 0.06 * (difficulty - 3)
        return min(0.95, max(0.08, p))

    def answer(self, node_id: str, difficulty: int) -> bool:
        return self.rng.random() < self.p_correct(node_id, difficulty)

    def pick_question(self, node_id: str, target: int) -> Question:
        pool = self.qbn[node_id]
        cand = choose_question([QuestionCandidate(q.id, q.difficulty, self.seen.get(q.id, 0)) for q in pool], target)
        self.seen[cand.id] = self.seen.get(cand.id, 0) + 1
        return next(q for q in pool if q.id == cand.id)

    def answer_question(self, question: Question, node_id: str, context: str, at: datetime):
        correct = self.answer(node_id, question.difficulty)
        self.xp += 10 if correct else 3
        return learning.record_answer(self.db, self.sid, question, correct, context, at=at)

    # --- etapas ----------------------------------------------------------
    def placement(self, at: datetime) -> None:
        pl = Placement(self.lg.graph, self.profile.grade, PlacementConfig(32))
        session = PlacementSession(student_id=self.sid, total=32, started_at=at, answers=[])
        while (node := pl.next_node()) is not None:
            question = self.pick_question(node, 3)
            correct = self.answer(node, question.difficulty)
            pl.record(node, correct)
            session.answers.append([node, question.id, correct])
            at += timedelta(minutes=2)
            self.db.add(AnswerEvent(student_id=self.sid, question_id=question.id, context="nivelamento",
                                    correct=correct, nodes=[[node, 1]], answered_at=at))
        session.status = "concluido"
        session.finished_at = at
        self.db.add(session)
        learning.apply_placement(self.db, self.sid, pl.estimates(self.lg.params))
        self.profile.placement_status = "concluido"

    def diagnose(self, target: str, at: datetime, finish: bool = True, forced_wrong: frozenset = frozenset()):
        """Mesmo fluxo da API: sondagens do diagnóstico e, se `finish`, a seção de revisão inteira."""
        session = diagnostico.start(self.db, self.sid, target, "erro", at)
        while (node := diagnostico.next_probe(self.db, session)) is not None:
            at += timedelta(minutes=1)
            question = self.pick_question(node, 3)
            if node in forced_wrong:
                outcome = learning.record_answer(self.db, self.sid, question, False, "diagnostico", at=at)
            else:
                outcome = self.answer_question(question, node, "diagnostico", at)
            diagnostico.record_probe(self.db, session, node, outcome.correct, outcome.mastery_after.get(node), at)
        while finish and (pos := diagnostico.current_step(session)) is not None:
            node = pos[1]["node_id"]
            at += timedelta(minutes=2)
            outcome = self.answer_question(self.pick_question(node, 2), node, "revisao", at)
            diagnostico.record_review(self.db, session, node, outcome.correct, at)
        return session

    def play_game(self, at: datetime) -> None:
        games = [g for g in minigame_service.catalog(self.db, self.sid) if g["available"]]
        if not games:
            return
        g = self.rng.choice(games)
        started = minigame_service.start(self.db, self.sid, g["template_id"], g["mode"], g["node_id"], at=at)
        session = self.db.get(MinigameSession, started["session_id"])
        variant = self.db.get(MinigameVariant, session.variant_id)
        impl = find_game(variant.template_id, variant.mode, variant.node_id).impl
        skill = self.p_correct(g["node_id"], variant.level + 1)
        submission = impl.simulate(variant.params, session.public, skill, self.rng)
        if variant.template_id == "palavra_secreta":
            session.guesses = submission["guesses"]
        at += timedelta(minutes=4)
        result = minigame_service.finish(self.db, self.sid, session.id, submission, at=at)
        q = result["challenge"]
        right = self.answer(g["node_id"], q["difficulty"])
        question = self.db.get(Question, q["id"])
        response = question.answer if right else "0"
        minigame_service.challenge(self.db, self.sid, session.id, response, at=at + timedelta(minutes=1))

    def study_day(self, day_start: datetime, n_answers: int, allow_diagnosis: bool) -> None:
        at = day_start
        diagnosed = False
        for _ in range(n_answers):
            evs = learning.evaluations(self.db, self.sid)
            node = next_node_to_study(self.lg.graph, evs)
            if node is None:
                return
            m = learning.masteries(self.db, self.sid)[node]
            question = self.pick_question(node, target_difficulty(m))
            at += timedelta(minutes=3)
            outcome = self.answer_question(question, node, "estudo", at)
            if not outcome.correct and allow_diagnosis and not diagnosed and self.rng.random() < 0.5:
                self.diagnose(node, at)
                diagnosed = True
        gamification_service.after_activity(self.db, self.sid, "questao", "respondeu", {"n": n_answers}, at)
        if self.rng.random() < 0.35:
            self.play_game(at + timedelta(minutes=5))

    def run(self, as_of: datetime, last_active_days_ago: int, open_review_target: str | None) -> None:
        start = (as_of - timedelta(days=SIM_DAYS)).replace(hour=14, minute=0, second=0, microsecond=0)
        self.placement(start)
        learning.snapshot(self.db, self.sid, start.date())
        for d in range(SIM_DAYS - 1, last_active_days_ago - 1, -1):
            day = (as_of - timedelta(days=d)).replace(hour=15, minute=self.rng.randint(0, 50), second=0, microsecond=0)
            if d == last_active_days_ago or self.rng.random() < 0.55:
                self.study_day(day, self.rng.randint(3, 6), allow_diagnosis=True)
            learning.snapshot(self.db, self.sid, day.date())
        if open_review_target:
            self.recent_struggle(as_of - timedelta(days=last_active_days_ago), open_review_target)
        self.profile.xp += self.xp
        self.profile.avatar = demo_avatar(self.sid, self.profile.xp)
        gamification_service.award(self.db, self.sid, as_of - timedelta(days=last_active_days_ago))
        self.db.flush()


    def recent_struggle(self, day: datetime, target: str) -> None:
        """Roteiro da demo: o aluno erra questões do nó-alvo que também cobram os nós fracos.

        Como as questões posteriores continuam atualizando o domínio das habilidades
        marcadas, os nós fracos caem; o diagnóstico então encontra a lacuna e deixa uma
        seção de revisão aberta.
        """
        at = day.replace(hour=17, minute=0, second=0, microsecond=0)
        multi = [
            q for node_qs in self.qbn.values() for q in node_qs
            if len(q.skills) > 1 and {s.node_id for s in q.skills} & self.weak
            and {s.node_id for s in q.skills} & ({target} | set(self.lg.graph.dependents(target)) | self.weak)
        ]
        for question in sorted(multi, key=lambda q: q.id)[:3]:
            at += timedelta(minutes=3)
            learning.record_answer(self.db, self.sid, question, False, "estudo", at=at)
        at += timedelta(minutes=3)
        learning.record_answer(self.db, self.sid, self.pick_question(target, 3), False, "estudo", at=at)
        self.diagnose(target, at, finish=False, forced_wrong=frozenset(self.weak))


def questions_by_primary_node(db: Session) -> dict[str, list[Question]]:
    out: dict[str, list[Question]] = {}
    for q in db.scalars(select(Question)).all():
        primary = min(q.skills, key=lambda s: s.position).node_id
        out.setdefault(primary, []).append(q)
    return out


def simulate_all(db: Session, synthetic: list[tuple[str, str]], as_of: datetime | None = None) -> None:
    from app.seed import accounts as acc

    as_of = as_of or utcnow()
    qbn = questions_by_primary_node(db)
    for fam in acc.FAMILIES:
        for child in fam.children:
            if child.placement_done:
                target = "EF07MA18" if child.id == "aluno-lucas" else None
                StudentSim(db, child.id, child.ability, child.weak_nodes, qbn).run(as_of, 2, target)
    abilities = {name: (m, p) for students in acc.CLASS_STUDENTS.values() for name, m, p in students}
    names = {sid: name for sid, name in _names(db, [s for s, _ in synthetic]).items()}
    for sid, class_id in synthetic:
        sim = StudentSim(db, sid, abilities[names[sid]], acc.CLASS_WEAK_NODES.get(class_id, ()), qbn)
        sim.run(as_of, sim.rng.randint(0, 5), None)


def _names(db: Session, ids: list[str]) -> dict[str, str]:
    from app.models import User

    return {u.id: u.name for u in db.scalars(select(User).where(User.id.in_(ids))).all()}
