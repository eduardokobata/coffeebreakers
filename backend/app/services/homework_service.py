"""Tarefas de casa do professor.

- O professor cria as questões (formulário) ou envia um arquivo: o OCR lê, o LLM
  separa em questões e alternativas, e o professor confirma o texto, escolhe a
  habilidade (peso 1 ou 2) e informa o gabarito. A IA nunca escreve gabaritos.
- Só alunos das turmas do professor, com consentimento, recebem tarefas.
- As respostas atualizam o domínio como qualquer outra e podem abrir o diagnóstico.
"""

from collections import defaultdict
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.seletor import answer_feedback, maybe_start_diagnosis
from app.domain.answers import is_correct, parse_numeric
from app.domain.selector import TRUST_LABELS, TrustLevel
from app.domain.weights import SkillTag, WeightError, validate_tags
from app.errors import NotFound
from app.llm import LLMUnavailable, get_provider
from app.llm.ocr import get_ocr
from app.models import Homework, HomeworkAnswer, HomeworkItem, HomeworkTarget, SchoolClass, User
from app.models.base import utcnow
from app.services import access, graph_service, learning

TEACHER_LABEL = TRUST_LABELS[TrustLevel.PROFESSOR]


class HomeworkError(ValueError):
    pass


def validate_item(db: Session, item: dict, index: int) -> list[str]:
    lg = graph_service.load(db)
    where = f"questão {index + 1}"
    problems = []
    if not item.get("stem", "").strip():
        problems.append(f"{where}: enunciado vazio")
    kind = item.get("kind")
    answer = (item.get("answer") or "").strip()
    if not answer:
        problems.append(f"{where}: informe o gabarito")
    if kind == "multipla_escolha":
        options = [o.strip() for o in item.get("options") or [] if o.strip()]
        if len(options) < 2 or len(set(options)) != len(options):
            problems.append(f"{where}: precisa de 2 ou mais alternativas diferentes")
        elif answer and answer not in options:
            problems.append(f"{where}: o gabarito precisa ser uma das alternativas")
    elif kind == "numerica":
        if answer and parse_numeric(answer) is None:
            problems.append(f"{where}: gabarito numérico inválido")
    else:
        problems.append(f"{where}: tipo inválido")
    if not 1 <= int(item.get("difficulty", 3)) <= 5:
        problems.append(f"{where}: dificuldade deve ser de 1 a 5")
    skills = item.get("skills") or []
    try:
        validate_tags([SkillTag(s["node_id"], s["weight"]) for s in skills])
    except (WeightError, KeyError) as exc:
        problems.append(f"{where}: {exc}")
        return problems
    unknown = [s["node_id"] for s in skills if s["node_id"] not in lg.nodes]
    if unknown:
        problems.append(f"{where}: habilidade desconhecida {', '.join(unknown)}")
    elif len({lg.graph.discipline_of(s["node_id"]) for s in skills}) > 1:
        problems.append(f"{where}: as habilidades precisam ser da mesma disciplina")
    return problems


def _resolve_targets(db: Session, teacher: User, class_id: str | None, student_ids: list[str]) -> tuple[SchoolClass | None, list[str]]:
    mine = access.teacher_student_ids(db, teacher.id)
    cls = None
    targets: list[str] = []
    if class_id:
        cls = db.get(SchoolClass, class_id)
        if cls is None or cls.teacher_id != teacher.id:
            raise NotFound("turma não encontrada")
        targets = [m.student_id for m in cls.members]
    for sid in student_ids:
        if sid not in mine:
            raise PermissionError("só é possível atribuir tarefas a alunos das suas turmas")
        if sid not in targets:
            targets.append(sid)
    targets = [sid for sid in targets if access.has_consent(db, sid)]  # portão de consentimento
    if not targets:
        raise HomeworkError("escolha uma turma ou alunos")
    return cls, targets


def create(db: Session, teacher: User, *, title: str, instructions: str | None, due_date: date | None,
           class_id: str | None, student_ids: list[str], items: list[dict], source: str = "formulario",
           ocr_text: str | None = None) -> Homework:
    if not title.strip():
        raise HomeworkError("dê um título à tarefa")
    if not items:
        raise HomeworkError("a tarefa precisa de pelo menos uma questão")
    problems = [p for i, item in enumerate(items) for p in validate_item(db, item, i)]
    if problems:
        raise HomeworkError("; ".join(problems))
    cls, targets = _resolve_targets(db, teacher, class_id, student_ids)
    hw = Homework(teacher_id=teacher.id, class_id=cls.id if cls else None, title=title.strip(),
                  instructions=instructions, due_date=due_date, source=source, ocr_text=ocr_text)
    hw.items = [
        HomeworkItem(
            position=i, stem=it["stem"].strip(), kind=it["kind"],
            options=[o.strip() for o in it.get("options") or [] if o.strip()] or None,
            answer=it["answer"].strip(), difficulty=int(it.get("difficulty", 3)),
            skills=[[s["node_id"], int(s["weight"])] for s in it["skills"]],
        )
        for i, it in enumerate(items)
    ]
    hw.targets = [HomeworkTarget(student_id=sid) for sid in targets]
    db.add(hw)
    db.commit()
    return hw


def draft_from_upload(filename: str, data: bytes) -> dict:
    ocr = get_ocr().extract(filename, data)
    try:
        items = get_provider().structure_homework(ocr.text)
        message = "Confira o texto lido, escolha a habilidade de cada questão e informe o gabarito."
    except LLMUnavailable:
        items = []
        message = "Não foi possível separar as questões automaticamente. Use o texto lido para digitá-las."
    return {
        "ocr_text": ocr.text, "engine": ocr.engine, "simulated": ocr.simulated,
        "items": [{"stem": d.stem, "kind": d.kind, "options": list(d.options) if d.options else None,
                   "answer": None, "difficulty": 3, "skills": []} for d in items],
        "message": message,
    }


# --- consultas ------------------------------------------------------------------

def _answers(db: Session, hw: Homework) -> list[HomeworkAnswer]:
    return list(db.scalars(select(HomeworkAnswer).where(HomeworkAnswer.homework_id == hw.id)).all())


def _skills(db: Session, item: HomeworkItem) -> list[dict]:
    lg = graph_service.load(db)
    return [{"node_id": n, "title": lg.nodes[n].title, "weight": w} for n, w in item.skills]


def teacher_summary(db: Session, hw: Homework) -> dict:
    answers = _answers(db, hw)
    per_student: dict[str, int] = defaultdict(int)
    for a in answers:
        per_student[a.student_id] += 1
    n_items = len(hw.items)
    cls = db.get(SchoolClass, hw.class_id) if hw.class_id else None
    return {
        "id": hw.id, "title": hw.title, "instructions": hw.instructions, "source": hw.source,
        "due_date": hw.due_date.isoformat() if hw.due_date else None, "created_at": hw.created_at.isoformat(),
        "class": {"id": cls.id, "name": cls.name} if cls else None,
        "items": n_items, "targets": len(hw.targets),
        "completed": sum(1 for sid in per_student if per_student[sid] >= n_items),
        "started": len(per_student),
        "correct_rate": round(sum(a.correct for a in answers) / len(answers), 3) if answers else None,
        "label": TEACHER_LABEL,
    }


def teacher_list(db: Session, teacher: User) -> list[dict]:
    rows = db.scalars(select(Homework).where(Homework.teacher_id == teacher.id).order_by(Homework.created_at.desc())).all()
    return [teacher_summary(db, hw) for hw in rows]


def _own(db: Session, teacher: User, homework_id: str) -> Homework:
    hw = db.get(Homework, homework_id)
    if hw is None or hw.teacher_id != teacher.id:
        raise NotFound("tarefa não encontrada")
    return hw


def teacher_detail(db: Session, teacher: User, homework_id: str) -> dict:
    hw = _own(db, teacher, homework_id)
    answers = _answers(db, hw)
    names = {u.id: u.name for u in db.scalars(select(User).where(User.id.in_([t.student_id for t in hw.targets]))).all()}
    by_item: dict[str, dict[str, HomeworkAnswer]] = defaultdict(dict)
    for a in answers:
        by_item[a.item_id][a.student_id] = a
    return {
        **teacher_summary(db, hw),
        "ocr_text": hw.ocr_text,
        "students": [{"id": t.student_id, "name": names.get(t.student_id, t.student_id)} for t in hw.targets],
        "questions": [
            {
                "id": it.id, "position": it.position, "stem": it.stem, "kind": it.kind, "options": it.options,
                "answer": it.answer, "difficulty": it.difficulty, "skills": _skills(db, it),
                "results": {sid: {"response": a.response, "correct": a.correct} for sid, a in by_item[it.id].items()},
                "correct_rate": round(sum(a.correct for a in by_item[it.id].values()) / len(by_item[it.id]), 3)
                if by_item[it.id] else None,
            }
            for it in hw.items
        ],
    }


def _assigned(db: Session, student_id: str, homework_id: str) -> Homework:
    hw = db.get(Homework, homework_id)
    if hw is None or student_id not in {t.student_id for t in hw.targets}:
        raise NotFound("tarefa não encontrada")
    return hw


def student_list(db: Session, student_id: str) -> list[dict]:
    access.require_consent(db, student_id)
    ids = db.scalars(select(HomeworkTarget.homework_id).where(HomeworkTarget.student_id == student_id)).all()
    out = []
    for hw in db.scalars(select(Homework).where(Homework.id.in_(ids)).order_by(Homework.created_at.desc())).all():
        mine = [a for a in _answers(db, hw) if a.student_id == student_id]
        teacher = db.get(User, hw.teacher_id)
        out.append({
            "id": hw.id, "title": hw.title, "teacher": teacher.name,
            "due_date": hw.due_date.isoformat() if hw.due_date else None,
            "items": len(hw.items), "answered": len(mine), "correct": sum(a.correct for a in mine),
            "label": TEACHER_LABEL,
        })
    return out


def student_detail(db: Session, student_id: str, homework_id: str) -> dict:
    access.require_consent(db, student_id)
    hw = _assigned(db, student_id, homework_id)
    mine = {a.item_id: a for a in _answers(db, hw) if a.student_id == student_id}
    return {
        "id": hw.id, "title": hw.title, "instructions": hw.instructions, "teacher": db.get(User, hw.teacher_id).name,
        "due_date": hw.due_date.isoformat() if hw.due_date else None, "label": TEACHER_LABEL,
        "trust": TrustLevel.PROFESSOR.value,
        "questions": [
            {
                "id": it.id, "position": it.position, "stem": it.stem, "kind": it.kind, "options": it.options,
                "difficulty": it.difficulty, "skills": _skills(db, it),
                # o gabarito só aparece depois que o aluno respondeu
                "answered": it.id in mine,
                "response": mine[it.id].response if it.id in mine else None,
                "correct": mine[it.id].correct if it.id in mine else None,
                "expected": it.answer if it.id in mine else None,
            }
            for it in hw.items
        ],
    }


def answer(db: Session, student_id: str, homework_id: str, item_id: str, response: str,
           at: datetime | None = None) -> dict:
    access.require_consent(db, student_id)
    hw = _assigned(db, student_id, homework_id)
    item = next((i for i in hw.items if i.id == item_id), None)
    if item is None:
        raise NotFound("questão não encontrada")
    if db.scalar(select(HomeworkAnswer).where(HomeworkAnswer.item_id == item.id, HomeworkAnswer.student_id == student_id)):
        raise HomeworkError("esta questão já foi respondida")
    at = at or utcnow()
    correct = is_correct(item.kind, item.answer, response)
    tags = [SkillTag(n, w) for n, w in item.skills]
    before = learning.evaluations(db, student_id)
    outcome = learning.record_tagged_answer(db, student_id, tags, correct, "tarefa", response=response, at=at,
                                            homework_item_id=item.id)
    db.add(HomeworkAnswer(homework_id=hw.id, item_id=item.id, student_id=student_id, response=response,
                          correct=correct, answered_at=at))
    # Suposição do design: respostas de tarefa podem abrir o diagnóstico e a seção de revisão.
    started = maybe_start_diagnosis(db, student_id, tags, correct, outcome.mastery_after, at)
    return answer_feedback(db, student_id, before, outcome, correct, item.answer, None, started,
                           feature="tarefa", action="respondeu", meta={"tarefa": hw.id, "acertou": correct}, now=at)
