"""Agente tutor: tira-dúvidas com IA depois que o aluno erra uma questão.

O escopo é estreito de propósito (segurança para crianças):
1. Só abre para uma questão que o próprio aluno acabou de errar; a resposta dele vem
   do registro da tentativa, não do cliente.
2. O LLM recebe só a questão, a resolução aprovada e o conteúdo aprovado do nó, com
   regras de tom e de assunto (prompts.TUTOR_SYSTEM).
3. A resposta é conferida por código (contas, links/contatos, tamanho). Se o LLM falhar
   ou a conferência recusar, o aluno recebe a explicação guiada montada só com o
   conteúdo aprovado (llm.mock.guided_reply), e o motivo fica no log.
4. Os atalhos "Explica de outro jeito" e "Me dá um exemplo" têm resposta fixa, sem LLM
   (llm.mock.canned_reply). Só a pergunta livre vai para o LLM.
5. Texto escrito pelo LLM chega ao aluno com o aviso AI_NOTICE no fim da mensagem.
"""

import logging
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.domain.grounding import check_arithmetic
from app.errors import NotFound
from app.llm import LLMUnavailable, get_provider
from app.llm.base import TutorContext, TutorTurn
from app.llm.mock import canned_intent, canned_reply, guided_reply
from app.models import AnswerEvent, Question
from app.services import access, content_service

log = logging.getLogger("app.tutor")

MAX_REPLY_CHARS = 1500
_CONTACT = re.compile(r"https?://|www\.|\S+@\S+\.\w+", re.IGNORECASE)

LABEL_LLM = "Resposta gerada por IA a partir da resolução aprovada e conferida automaticamente."
LABEL_GUIDED = "Explicação montada a partir da resolução aprovada."
# Vai no fim de toda mensagem escrita pelo LLM (o front mostra em letra menor; ver TutorChat.tsx).
AI_NOTICE = "Resposta gerada por IA, pode conter erros."


class TutorDisabled(RuntimeError):
    """TUTOR_ENABLED=false: a rota responde 501."""


def enabled() -> bool:
    return get_settings().tutor_enabled


def _last_wrong_answer(db: Session, student_id: str, question_id: str) -> AnswerEvent | None:
    last = db.scalar(select(AnswerEvent).where(
        AnswerEvent.student_id == student_id, AnswerEvent.question_id == question_id,
    ).order_by(AnswerEvent.answered_at.desc()).limit(1))
    return last if last is not None and not last.correct else None


def check_reply(text: str) -> list[str]:
    problems = check_arithmetic(text)
    if _CONTACT.search(text):
        problems.append("resposta com link ou contato")
    if len(text) > MAX_REPLY_CHARS:
        problems.append(f"resposta longa demais ({len(text)} caracteres)")
    return problems


def reply(db: Session, student_id: str, question_id: str, message: str, history: list[TutorTurn],
          node_id: str | None = None) -> dict:
    if not enabled():
        raise TutorDisabled()
    access.require_consent(db, student_id)
    question = db.get(Question, question_id)
    if question is None or question.status != "aprovado":
        raise NotFound("questão não encontrada")
    attempt = _last_wrong_answer(db, student_id, question_id)
    if attempt is None:
        raise ValueError("o tira-dúvidas abre depois de você errar esta questão")
    if sum(1 for t in history if t.role == "aluno") >= get_settings().tutor_max_messages:
        raise ValueError("chegamos ao limite de perguntas desta questão; siga para a próxima ou fale com o professor")

    skills = [s.node_id for s in sorted(question.skills, key=lambda s: s.position)]
    node = node_id if node_id in skills else skills[0]
    ctx = TutorContext(
        node=content_service.node_context(db, node), stem=question.stem,
        options=tuple(question.options) if question.options else None,
        expected=question.answer, solution=question.solution, student_response=attempt.response,
    )

    intent = canned_intent(message)
    if intent is not None:
        return {
            "reply": canned_reply(ctx, history, intent),
            "node_id": node,
            "generated_by": "padrao",
            "fallback": False,
            "label": LABEL_GUIDED,
        }

    # O aviso de IA é nosso, não do modelo: sai do histórico para o LLM não imitá-lo.
    history = [TutorTurn(t.role, strip_notice(t.text)) for t in history]
    provider = get_provider()
    text, problems = None, []
    try:
        text = provider.tutor_reply(ctx, history, message).replace("**", "").strip()
        problems = check_reply(text)
    except LLMUnavailable as exc:
        problems = [f"LLM indisponível: {exc}"]
    fallback = bool(problems)
    if fallback:
        log.warning("tutor: usando explicação guiada (questão %s): %s", question_id, "; ".join(problems))
        text = guided_reply(ctx, history, message)
    guided = fallback or provider.name == "mock"
    return {
        "reply": text if guided else f"{text}\n\n{AI_NOTICE}",
        "node_id": node,
        "generated_by": "padrao" if fallback else f"llm:{provider.name}",
        "fallback": fallback,
        "label": LABEL_GUIDED if guided else LABEL_LLM,
    }


def strip_notice(text: str) -> str:
    return text.removesuffix(AI_NOTICE).rstrip() if text.endswith(AI_NOTICE) else text
