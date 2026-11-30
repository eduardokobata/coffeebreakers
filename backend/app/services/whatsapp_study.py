"""Apresenta o ciclo existente em mensagens curtas, sem duplicar regra pedagógica."""

import logging

from sqlalchemy.orm import Session

from app.agents import seletor
from app.errors import NotFound
from app.models import WhatsAppConversation
from app.services import placement_service

log = logging.getLogger("app.whatsapp")


def _conversation(db: Session, student_id: str) -> WhatsAppConversation:
    row = db.get(WhatsAppConversation, student_id)
    if row is None:
        row = WhatsAppConversation(student_id=student_id)
        db.add(row)
        db.flush()
    return row


def _render(question: dict, intro: str = "") -> str:
    letters = "ABCD"
    options = "\n".join(f"{letters[i]}) {value}" for i, value in enumerate(question.get("options", [])[:4]))
    return f"{intro}\n\n{question['stem']}\n{options}\n\nResponda A, B, C ou D.".strip()


def _save_question(db: Session, student_id: str, question: dict, context: str, phase: str) -> str:
    row = _conversation(db, student_id)
    row.question_id, row.context, row.phase = question["id"], context, phase
    db.commit()
    return _render(question)


def help_message() -> str:
    return ("Envie COMEÇAR para estudar. Responda às questões com A, B, C ou D "
            "(ou 1, 2, 3, 4). Envie STATUS para ver seu momento ou PARAR para pausar.")


def pause(db: Session, student_id: str) -> str:
    row = _conversation(db, student_id)
    row.phase = "pausado"
    db.commit()
    return "Tudo bem, sua atividade ficou pausada. Envie COMEÇAR quando quiser continuar."


def status(db: Session, student_id: str) -> str:
    row = _conversation(db, student_id)
    if row.phase == "pausado":
        return "Seu estudo está pausado. Envie COMEÇAR para continuar."
    if row.question_id:
        return "Há uma atividade esperando sua resposta. Envie A, B, C ou D."
    return "Você está pronto para estudar. Envie COMEÇAR."


def next_message(db: Session, student_id: str) -> str:
    row = _conversation(db, student_id)
    if row.question_id and row.context:
        from app.models import Question
        question = db.get(Question, row.question_id)
        if question:
            # PARAR não descarta a atividade: COMEÇAR volta exatamente à mesma questão.
            row.phase = row.context
            db.commit()
            return _render({"stem": question.stem, "options": question.options})
    activity = seletor.next_activity(db, student_id, multiple_choice_only=True)
    if activity["kind"] == "nivelamento_pendente":
        session = placement_service.start(db, student_id, quick=True)
        state = placement_service.state(db, session, multiple_choice_only=True)
        if state["question"]:
            return _save_question(db, student_id, state["question"], "nivelamento", "nivelamento")
        activity = seletor.next_activity(db, student_id, multiple_choice_only=True)
    if activity["kind"] in {"questao", "sondagem", "revisao", "retorno"}:
        return _save_question(db, student_id, activity["question"], activity["context"], activity["kind"])
    row.question_id, row.context, row.phase = None, None, activity["kind"]
    db.commit()
    return activity.get("message") or activity.get("banner") or "Não há atividade disponível agora."


def _clear_pending(row: WhatsAppConversation) -> None:
    row.question_id, row.context = None, None


def answer_message(db: Session, student_id: str, response: str) -> str:
    """Corrige a questão pendente exatamente uma vez e só então busca a próxima.

    A questão pendente é consumida na mesma transação que registra a resposta: se o
    estado não fosse limpo antes de ``next_message``, a retomada de atividade pausada
    reenviaria a mesma questão para sempre.
    """
    row = db.get(WhatsAppConversation, student_id)
    if row is None or not row.question_id or not row.context:
        return "Envie COMEÇAR para receber uma atividade."
    from app.models import Question
    question = db.get(Question, row.question_id)
    answer = response.strip().upper()
    option_index = "ABCD".index(answer) if answer in "ABCD" and len(answer) == 1 else (
        int(answer) - 1 if answer in {"1", "2", "3", "4"} else None
    )
    if option_index is None or question is None or len(question.options) <= option_index:
        return "Responda com A, B, C ou D."
    answer = question.options[option_index]
    question_id, context = row.question_id, row.context
    _clear_pending(row)
    try:
        if context == "nivelamento":
            result = placement_service.answer(db, student_id, question_id, answer, multiple_choice_only=True)
        else:
            result = seletor.answer(db, student_id, question_id, answer, context)
    except (ValueError, NotFound):
        # Questão que deixou de ser a atual (ex.: diagnóstico avançou pela web): descarta e segue.
        db.rollback()
        row = _conversation(db, student_id)
        _clear_pending(row)
        db.commit()
        log.info("whatsapp: questão pendente obsoleta descartada (contexto=%s)", context)
        return "Essa atividade já não está mais disponível. Vamos para a próxima!\n\n" + next_message(db, student_id)
    log.info("whatsapp: resposta corrigida (contexto=%s, correta=%s)", context, result["correct"])

    if context == "nivelamento":
        feedback = "✅ Acertou!" if result["correct"] else "Tudo bem, vamos aprender juntos."
        state = result["state"]
        if state["question"]:
            return feedback + "\n\n" + _save_question(db, student_id, state["question"], "nivelamento", "nivelamento")
        return feedback + "\n\nNivelamento concluído!\n\n" + next_message(db, student_id)
    feedback = "✅ Acertou!" if result["correct"] else f"❌ A resposta correta era: {result['expected']}."
    if result.get("solution"):
        feedback += f"\n{result['solution']}"
    return feedback + "\n\n" + next_message(db, student_id)
