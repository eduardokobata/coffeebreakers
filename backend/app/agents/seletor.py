"""Agente seletor de conteúdo + ciclo de estudo (fluxo típico da seção 6).

1. O aluno responde; o código atualiza o BKT de cada nó marcado pelos pesos.
2. Erro ou domínio abaixo de 50% -> o diagnóstico investiga e insere uma seção de revisão.
3. O seletor escolhe o próximo item (nível da questão e profundidade da explicação).
4. O mantenedor do grafo atualiza a camada pessoal (feito ao fim do diagnóstico).
"""

from sqlalchemy.orm import Session

from app.agents import diagnostico
from app.domain.answers import is_correct
from app.domain.diagnosis import diagnosis_target
from app.domain.gamification import xp_for_answer
from app.domain.node_state import NodeState, is_completed
from app.domain.selector import explanation_variant, next_node_to_study, target_difficulty
from app.domain.weights import SkillTag
from app.errors import NotFound
from app.models import DiagnosisSession, Question, StudentProfile
from app.models.base import utcnow
from app.services import access, content_service, gamification_service, graph_service, learning, questions

REVIEW_DIFFICULTY = 2
PROBE_DIFFICULTY = 3


def transitions(before: dict, after: dict) -> tuple[list[str], list[str]]:
    """Nós que acabaram de ser concluídos e nós que acabaram de ser liberados."""
    completed = [n for n in after if is_completed(after[n].state) and not is_completed(before[n].state)]
    unlocked = [n for n in after if before[n].state == NodeState.BLOQUEADO and after[n].state != NodeState.BLOQUEADO]
    return completed, unlocked


def _node(db: Session, node_id: str) -> dict:
    lg = graph_service.load(db)
    return {"id": node_id, "title": lg.nodes[node_id].title, "chapter": lg.graph.chapter_of(node_id).title,
            "discipline": lg.graph.discipline_of(node_id)}


# No canal de conversa, não reenviar uma das últimas N questões respondidas se houver alternativa.
CHANNEL_REPEAT_WINDOW = 2


def next_activity(db: Session, student_id: str, node_id: str | None = None, multiple_choice_only: bool = False) -> dict:
    access.require_consent(db, student_id)
    profile = db.get(StudentProfile, student_id)
    if profile.placement_status != "concluido":
        return {"kind": "nivelamento_pendente",
                "message": "Antes de começar, faça o teste de nivelamento para montarmos a sua trilha."}
    limits = gamification_service.limits(db, student_id)
    if limits.cap_reached:
        return {"kind": "pausa", "message": f"Você já estudou {limits.daily_cap_min} minutos hoje. Hora de descansar."}

    session = diagnostico.active(db, student_id)
    if session and session.status == "investigando":
        probe = diagnostico.next_probe(db, session)
        q = _pick_or_none(db, student_id, probe, PROBE_DIFFICULTY, multiple_choice_only) if probe else None
        if q:
            return {
                "kind": "sondagem", "context": "diagnostico", "node": _node(db, probe),
                "question": questions.question_dict(db, q), "diagnosis": diagnostico.summary(db, session),
                "banner": f"Antes de seguir, uma conferência rápida de uma base: “{_node(db, probe)['title']}”.",
            }
    if session and session.status == "revisao":
        _, step = diagnostico.current_step(session)
        step_node = step["node_id"]
        m = learning.masteries(db, student_id)[step_node]
        target = session.target_node_id
        if step["kind"] == "revisao":
            difficulty = REVIEW_DIFFICULTY
            explanation = content_service.explanation(db, step_node, explanation_variant(m, NodeState.EM_REMEDIACAO).value)
            banner = (f"Seção de revisão: vamos fortalecer “{_node(db, step_node)['title']}”, "
                      f"que é a base de “{_node(db, target)['title']}”.")
        else:
            difficulty = target_difficulty(m)
            explanation = None
            banner = f"Base reforçada. Agora, de volta para “{_node(db, target)['title']}”."
        q = _pick_or_none(db, student_id, step_node, difficulty, multiple_choice_only)
        if q:
            return {
                "kind": step["kind"], "context": "revisao", "node": _node(db, step_node),
                "question": questions.question_dict(db, q), "explanation": explanation,
                "diagnosis": diagnostico.summary(db, session), "banner": banner,
            }

    lg = graph_service.load(db)
    evs = learning.evaluations(db, student_id)
    if node_id:
        if node_id not in lg.nodes:
            raise NotFound(f"habilidade não encontrada: {node_id}")
        if evs[node_id].state == NodeState.BLOQUEADO:
            missing = [p for p in lg.graph.prerequisites(node_id) if not is_completed(evs[p].state)]
            return {"kind": "bloqueado", "node": _node(db, node_id), "missing": [_node(db, p) for p in missing]}
        q = _study_question(db, student_id, node_id, multiple_choice_only)
    elif multiple_choice_only:
        node_id, q = _channel_study_choice(db, student_id, lg, evs)
        if node_id is None:
            return {"kind": "fim", "message": "Você concluiu todas as habilidades liberadas até agora."}
    else:
        node_id = next_node_to_study(lg.graph, evs)
        if node_id is None:
            return {"kind": "fim", "message": "Você concluiu todas as habilidades liberadas até agora."}
        q = _study_question(db, student_id, node_id, multiple_choice_only)
    return {"kind": "questao", "context": "estudo", "node": _node(db, node_id),
            "question": questions.question_dict(db, q), "state": evs[node_id].state.value}


def _study_question(db: Session, student_id: str, node_id: str, multiple_choice_only: bool) -> Question:
    m = learning.masteries(db, student_id)[node_id]
    target = target_difficulty(m, questions.recent_results(db, student_id, node_id))
    return questions.pick(db, student_id, node_id, target, multiple_choice_only=multiple_choice_only)


def _channel_study_choice(db: Session, student_id: str, lg, evs: dict) -> tuple[str | None, Question | None]:
    """Estudo em canal só de múltipla escolha (WhatsApp).

    O banco tem poucas questões objetivas por nó: escolher só pela prioridade fazia o
    aluno receber a mesma questão em sequência. Aqui ignoramos nós sem questão
    compatível e, se a escolhida acabou de ser respondida, passamos ao próximo nó
    prioritário. Sem alternativa, a repetição é aceita (melhor que travar).
    """
    available = questions.nodes_with_multiple_choice(db)
    candidates = {n: ev for n, ev in evs.items() if n in available}
    recent = questions.recent_question_ids(db, student_id, CHANNEL_REPEAT_WINDOW)
    first: tuple[str | None, Question | None] = (None, None)
    while (node_id := next_node_to_study(lg.graph, candidates)) is not None:
        q = _study_question(db, student_id, node_id, True)
        if first[0] is None:
            first = (node_id, q)
        if q.id not in recent:
            return node_id, q
        candidates = {n: ev for n, ev in candidates.items() if n != node_id}
    return first


def _pick_or_none(db: Session, student_id: str, node_id: str, difficulty: int, multiple_choice_only: bool):
    """Sondagem/revisão em canal só de múltipla escolha: sem questão compatível, segue o estudo regular.

    O diagnóstico continua aberto (a web o retoma); o canal só não fica preso num nó sem questão.
    """
    try:
        return questions.pick(db, student_id, node_id, difficulty, primary_only=True,
                              multiple_choice_only=multiple_choice_only)
    except NotFound:
        if not multiple_choice_only:
            raise
        return None


def answer(db: Session, student_id: str, question_id: str, response: str, context: str) -> dict:
    access.require_consent(db, student_id)
    question = db.get(Question, question_id)
    if question is None or question.status in ("em_revisao", "reprovada_verificacao", "rejeitada"):
        raise NotFound("questão não encontrada")  # rascunhos gerados nunca são corrigidos para aluno
    tagged = {s.node_id for s in question.skills}
    correct = is_correct(question.kind, question.answer, response)
    before = learning.evaluations(db, student_id)
    session = diagnostico.active(db, student_id)
    now = utcnow()
    started = None

    if context == "diagnostico":
        probe = diagnostico.next_probe(db, session) if session else None
        if probe is None or probe not in tagged:
            raise ValueError("esta questão não é a sondagem atual do diagnóstico")
        outcome = learning.record_answer(db, student_id, question, correct, "diagnostico", response, now)
        diagnostico.record_probe(db, session, probe, correct, outcome.mastery_after.get(probe), now)
    elif context == "revisao":
        pos = diagnostico.current_step(session) if session else None
        if pos is None or pos[1]["node_id"] not in tagged:
            raise ValueError("esta questão não é a etapa atual da revisão")
        outcome = learning.record_answer(db, student_id, question, correct, "revisao", response, now)
        diagnostico.record_review(db, session, pos[1]["node_id"], correct, now)
    elif context == "estudo":
        outcome = learning.record_answer(db, student_id, question, correct, "estudo", response, now)
        tags = [SkillTag(s.node_id, s.weight) for s in sorted(question.skills, key=lambda s: s.position)]
        started = maybe_start_diagnosis(db, student_id, tags, correct, outcome.mastery_after, now)
    else:
        raise ValueError(f"contexto inválido: {context}")

    review_done = context == "revisao" and session is not None and session.status == "concluido"
    return answer_feedback(
        db, student_id, before, outcome, correct, question.answer, question.solution, started,
        feature="revisao" if context in ("revisao", "diagnostico") else "questao",
        action="concluiu" if review_done else "respondeu", meta={"acertou": correct, "contexto": context}, now=now,
    )


def maybe_start_diagnosis(db: Session, student_id: str, tags: list[SkillTag], correct: bool,
                          mastery_after: dict[str, float], now) -> DiagnosisSession | None:
    """Erro ou domínio < 50% abre o diagnóstico (se não houver outro aberto nem um recente do mesmo nó)."""
    if diagnostico.active(db, student_id):
        return None
    target = diagnosis_target(tags, correct, mastery_after)
    if target and not diagnostico.recently_diagnosed(db, student_id, target, now):
        return diagnostico.start(db, student_id, target, "erro" if not correct else "dominio_baixo", now)
    return None


def answer_feedback(db: Session, student_id: str, before: dict, outcome: learning.AnswerOutcome, correct: bool,
                    expected: str, solution: str | None, started: DiagnosisSession | None, *, feature: str,
                    action: str, meta: dict, now) -> dict:
    """XP, conquistas e o retorno padrão de uma resposta (estudo, revisão, tarefa)."""
    lg = graph_service.load(db)
    after = outcome.evaluations
    completed, unlocked = transitions(before, after)
    profile = db.get(StudentProfile, student_id)
    xp = xp_for_answer(correct, len(completed))
    profile.xp += xp
    extra = gamification_service.after_activity(db, student_id, feature, action, meta, now)
    db.commit()
    active_now = diagnostico.active(db, student_id)
    return {
        "correct": correct,
        "expected": expected,
        "solution": solution,
        "updates": [
            {"node_id": n, "title": lg.nodes[n].title, "before": round(outcome.mastery_before[n], 4),
             "after": round(outcome.mastery_after[n], 4), "state": after[n].state.value}
            for n in outcome.mastery_after
        ],
        "completed": [_node(db, n) for n in completed],
        "unlocked": [_node(db, n) for n in unlocked],
        "xp_gained": xp,
        "xp_total": profile.xp,
        "diagnosis_started": started is not None and started.status != "concluido",
        "diagnosis": diagnostico.summary(db, active_now) if active_now else None,
        **extra,
    }
