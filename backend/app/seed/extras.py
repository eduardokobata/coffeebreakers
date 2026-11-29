"""Dados de demonstração para professor, revisão e mantenedor do grafo (rodam depois da simulação)."""

import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app import llm
from app.agents import mantenedor, redator
from app.models import ContentFlag, ContentItem, User
from app.models.base import utcnow
from app.seed import accounts as acc
from app.services import content_service, homework_service

HW_7B = {
    "title": "Revisão: frações e equações",
    "instructions": "Resolva com calma e mostre as contas no caderno.",
    "items": [
        {"stem": "Calcule 2/5 + 1/5.", "kind": "numerica", "answer": "3/5", "difficulty": 2,
         "skills": [{"node_id": "EF06MA10", "weight": 1}]},
        {"stem": "Resolva: x + 3/4 = 2. Quanto vale x?", "kind": "numerica", "answer": "5/4", "difficulty": 4,
         "skills": [{"node_id": "EF07MA18", "weight": 2}, {"node_id": "EF06MA10", "weight": 1}]},
        {"stem": "Qual fração é equivalente a 3/9?", "kind": "multipla_escolha", "options": ["1/3", "3/18", "9/3", "1/9"],
         "answer": "1/3", "difficulty": 2, "skills": [{"node_id": "EF06MA07", "weight": 1}]},
        {"stem": "O dobro de um número mais 6 é igual a 20. Qual é o número?", "kind": "numerica", "answer": "7",
         "difficulty": 3, "skills": [{"node_id": "EF07MA18", "weight": 2}, {"node_id": "EF07MA13", "weight": 1}]},
    ],
}

HW_6A = {
    "title": "Pontuação e ortografia",
    "instructions": "Tarefa enviada como foto da folha e conferida pela professora.",
    "items": [
        {"stem": "Qual sinal termina uma pergunta?", "kind": "multipla_escolha", "options": ["?", "!", "."],
         "answer": "?", "difficulty": 1, "skills": [{"node_id": "EF67LP33", "weight": 1}]},
        {"stem": "Em 'Ana, traga o livro', a vírgula separa:", "kind": "multipla_escolha",
         "options": ["o vocativo", "o verbo", "o objeto"], "answer": "o vocativo", "difficulty": 3,
         "skills": [{"node_id": "EF67LP33", "weight": 1}]},
        {"stem": "Qual palavra está escrita corretamente?", "kind": "multipla_escolha",
         "options": ["cansaço", "cançaço", "cansasso"], "answer": "cansaço", "difficulty": 2,
         "skills": [{"node_id": "EF67LP32", "weight": 1}]},
    ],
}


class _FaultyDemoProvider:
    """Simula uma geração com conta errada para a fila mostrar a rejeição automática."""

    name = "mock-defeituoso"

    def generate_explanation(self, node, variant):
        return f"{node.approved_text} Exemplo rápido: 0,5 + 0,25 = 0,8."


def load_homework(db: Session, as_of: datetime, simulate: bool) -> None:
    teacher = db.get(User, "prof-ana")
    hw7 = homework_service.create(db, teacher, class_id="turma-7b", student_ids=[], due_date=(as_of + timedelta(days=3)).date(),
                                  **HW_7B)
    hw6 = homework_service.create(db, teacher, class_id="turma-6a", student_ids=[], due_date=(as_of + timedelta(days=5)).date(),
                                  source="upload", ocr_text="(foto da folha) 1. Qual sinal termina uma pergunta? ...", **HW_6A)
    hw7.created_at = hw6.created_at = as_of - timedelta(days=2)
    if not simulate:
        db.commit()
        return
    abilities = {name: (m, p) for students in acc.CLASS_STUDENTS.values() for name, m, p in students}
    rng = random.Random(42)
    for hw, discipline in ((hw7, 0), (hw6, 1)):
        targets = [t.student_id for t in hw.targets if t.student_id != "aluno-lucas"]  # Lucas faz na demo
        for i, sid in enumerate(targets[: max(1, len(targets) * 2 // 3)]):
            skill = abilities.get(db.get(User, sid).name, (0.6, 0.6))[discipline]
            at = as_of - timedelta(hours=20 - i)
            for item in hw.items:
                right = rng.random() < 0.2 + 0.75 * skill - 0.05 * item.difficulty
                wrong = next((o for o in item.options or [] if o != item.answer), "0")
                homework_service.answer(db, sid, hw.id, item.id, item.answer if right else wrong, at=at)
                at += timedelta(minutes=2)


def load_review_queue(db: Session) -> None:
    # Explicações geradas uma vez e reaproveitadas (rótulo "pode conter erros"), com uso variado
    for node, variant, uses in (("EF06MA05", "aprofundada", 7), ("EF07MA04", "curta", 4), ("EF69LP05", "aprofundada", 3),
                                ("EF09LP08", "curta", 2), ("EF06MA30", "aprofundada", 1)):
        for _ in range(uses):
            content_service.explanation(db, node, variant)
    llm.set_provider(_FaultyDemoProvider())
    try:
        content_service.explanation(db, "EF06MA11", "curta")  # reprovada na verificação automática
    finally:
        llm.set_provider(None)

    def item(node, variant):
        return db.query(ContentItem).filter_by(node_id=node, variant=variant).first()

    now = utcnow()
    flags = [
        (item("EF06MA05", "aprofundada").id, None, "aluno-davi-martins", "Acho que tem um erro nesse texto."),
        (item("EF06MA05", "aprofundada").id, None, "aluno-bruno-costa", "Não entendi a parte do MMC."),
        (item("EF06MA10", "padrao").id, None, "aluno-mateus-teixeira", "O exemplo da soma é confuso."),
        (item("EF69LP05", "aprofundada").id, None, "resp-maria", "Texto um pouco difícil para a idade."),
        (None, "EF07MA17-q3", "aluno-otavio-pinto", "A resposta não seria 12 horas?"),
    ]
    for i, (content_id, question_id, who, reason) in enumerate(flags):
        db.add(ContentFlag(content_item_id=content_id, question_id=question_id, reported_by=who, reason=reason,
                           created_at=now - timedelta(hours=10 - i)))
    db.commit()


def load_extras(db: Session, simulate: bool, as_of: datetime | None = None) -> None:
    as_of = as_of or utcnow()
    load_homework(db, as_of, simulate)
    if simulate:
        load_review_queue(db)
        mantenedor.run_proposals(db)
        redator.run_daily(db)  # relatórios do dia já prontos para a demo
    db.commit()
