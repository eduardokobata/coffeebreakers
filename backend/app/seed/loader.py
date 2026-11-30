"""Carrega o seed no banco: grafo, conteúdo curado e contas de exemplo."""

import unicodedata
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.domain.graph import Chapter as DChapter
from app.domain.graph import Edge as DEdge
from app.domain.graph import KnowledgeGraph
from app.domain.graph import Node as DNode
from app.domain.graph import Section as DSection
from app.models import (
    Chapter,
    ClassMembership,
    ConsentRecord,
    ContentApproval,
    ContentItem,
    CorpusPassage,
    PrerequisiteEdge,
    Question,
    QuestionSkill,
    School,
    SchoolClass,
    Section,
    SkillNode,
    StudentProfile,
    User,
)
from app.models.base import utcnow
from app.seed import accounts as acc
from app.seed import lp_ef2, math_ef2
from app.seed.types import DisciplineSeed

SEEDS: list[DisciplineSeed] = [math_ef2.SEED, lp_ef2.SEED]
AUTHORIZED_BOOK = "Livro didático autorizado (corpus sintético da PoC)"


def validate_graph(seeds: list[DisciplineSeed] = SEEDS) -> KnowledgeGraph:
    """Monta o grafo de domínio a partir do seed (rejeita ciclos e vínculos entre disciplinas)."""
    return KnowledgeGraph.build(
        [DChapter(c.id, c.discipline, c.title, c.order) for s in seeds for c in s.chapters],
        [DSection(x.id, x.chapter_id, x.title, x.order) for s in seeds for x in s.sections],
        [DNode(n.id, n.section_id, n.title, n.grade, n.order, n.grade_max) for s in seeds for n in s.nodes],
        [DEdge(a, b) for s in seeds for a, b in s.edges],
    )


def load_graph_and_content(db: Session) -> None:
    validate_graph()
    for seed in SEEDS:
        for c in seed.chapters:
            db.add(Chapter(id=c.id, discipline=c.discipline, title=c.title, order=c.order, bncc_level=c.bncc_level))
        for s in seed.sections:
            db.add(Section(id=s.id, chapter_id=s.chapter_id, title=s.title, order=s.order, campo=s.campo))
        db.flush()
        for n in seed.nodes:
            db.add(SkillNode(
                id=n.id, section_id=n.section_id, title=n.title, description=n.description, grade=n.grade,
                grade_max=n.grade_max or n.grade, order=n.order, p_init=n.p_init, mapping_status=n.mapping_status,
            ))
        db.flush()
        for a, b in seed.edges:
            db.add(PrerequisiteEdge(prerequisite_id=a, dependent_id=b))
        for n in seed.nodes:
            db.add(ContentItem(node_id=n.id, kind="explicacao", variant="padrao", body=n.explanation, trust="aprovado"))
            if n.example:
                db.add(ContentItem(node_id=n.id, kind="exemplo_resolvido", body=n.example, trust="aprovado"))
            db.add(CorpusPassage(node_id=n.id, source_title=AUTHORIZED_BOOK,
                                 text=f"{n.description} {n.explanation}", terms=list(n.terms)))
            db.add(ContentApproval(node_id=n.id, status="aprovado", justification="Pacote inicial aprovado pela equipe."))
        for x in seed.extra_content:
            db.add(ContentItem(node_id=x.node_id, kind="explicacao", variant=x.variant, body=x.body,
                               trust=x.trust, generated_by=x.generated_by,
                               validated_at=utcnow() if x.trust == "gerado_validado" else None,
                               validated_by="prof-ana" if x.trust == "gerado_validado" else None))
        for qd in seed.questions:
            db.add(_question(qd))
    db.flush()


def _question(qd) -> Question:
    question = Question(
        id=qd.id, stem=qd.stem, kind="multipla_escolha" if qd.options else "numerica",
        options=list(qd.options) if qd.options else None, answer=qd.answer, solution=qd.solution,
        difficulty=qd.difficulty, source=qd.source,
    )
    question.skills = [QuestionSkill(node_id=node, weight=w, position=i) for i, (node, w) in enumerate(qd.skills)]
    return question


def sync_questions(db: Session) -> int:
    """Insere as questões curadas do seed que ainda não existem no banco (idempotente).

    Bancos criados antes de uma ampliação do banco de questões recebem as novas na subida
    da API, sem recriar nada nem tocar no que já existe (respostas, revisões, gerados).
    """
    existing = set(db.scalars(select(Question.id)).all())
    added = 0
    for seed in SEEDS:
        for qd in seed.questions:
            if qd.id not in existing:
                db.add(_question(qd))
                added += 1
    if added:
        db.commit()
    return added


def _slug(name: str) -> str:
    plain = unicodedata.normalize("NFD", name.lower())
    plain = "".join(ch for ch in plain if unicodedata.category(ch) != "Mn")
    return ".".join(plain.split())


def load_accounts(db: Session) -> list[tuple[str, str]]:
    """Cria escola, equipe, famílias, turmas e matrículas. Devolve (aluno, turma) sintéticos."""
    password = hash_password(acc.DEMO_PASSWORD)  # mesmo hash para todas as contas demo (seed rápido)
    now = utcnow()
    db.add(School(id=acc.SCHOOL_ID, name=acc.SCHOOL_NAME))
    for s in acc.STAFF:
        db.add(User(id=s.id, email=s.email, name=s.name, role=s.role, password_hash=password,
                    school_id=acc.SCHOOL_ID if s.school else None, birth_date=acc.demo_birth_date(s.id, s.role)))
    db.flush()
    for class_id, name, grade, teacher in acc.CLASSES:
        db.add(SchoolClass(id=class_id, school_id=acc.SCHOOL_ID, name=name, grade=grade, teacher_id=teacher))
    db.flush()

    def add_family(guardian_id, guardian_email, guardian_name, students):
        db.add(User(id=guardian_id, email=guardian_email, name=guardian_name, role="responsavel", password_hash=password,
                    birth_date=acc.demo_birth_date(guardian_id, "responsavel")))
        db.flush()
        for sid, email, name, grade, consent, class_id, school in students:
            db.add(User(id=sid, email=email, name=name, role="aluno", password_hash=password,
                        school_id=acc.SCHOOL_ID if school else None,
                        birth_date=acc.demo_birth_date(sid, "aluno", grade)))
            db.flush()
            db.add(StudentProfile(user_id=sid, guardian_id=guardian_id, grade=grade))
            if consent:
                db.add(ConsentRecord(guardian_id=guardian_id, student_id=sid, granted_at=now - timedelta(days=30)))
            if class_id:
                db.add(ClassMembership(class_id=class_id, student_id=sid, added_by="admin-carla",
                                       added_at=now - timedelta(days=28)))

    for fam in acc.FAMILIES:
        add_family(fam.id, fam.email, fam.name, [
            (c.id, c.email, c.name, c.grade, c.consent, c.class_id, c.class_id is not None or c.id == "aluno-pedro")
            for c in fam.children
        ])

    synthetic = []
    for class_id, students in acc.CLASS_STUDENTS.items():
        grade = next(g for cid, _, g, _ in acc.CLASSES if cid == class_id)
        for name, _, _ in students:
            slug = _slug(name)
            sid = f"aluno-{slug.replace('.', '-')}"
            add_family(f"resp-{sid}", f"resp.{slug}@familia.demo", f"Responsável de {name.split()[0]}",
                       [(sid, f"{slug}@aluno.demo", name, grade, True, class_id, True)])
            synthetic.append((sid, class_id))
    db.flush()
    return synthetic


def load_minigames(db: Session) -> None:
    """Pacote inicial: 3 variações por jogo (níveis 1–3), geradas por código, verificadas e aprovadas pela equipe."""
    from app.domain.minigames import GAMES
    from app.services.minigame_service import generate_variant

    for game in GAMES:
        for level in (1, 2, 3):
            variant = generate_variant(db, game, level, "aprovado", "codigo:pacote-inicial", 0)
            if variant.status != "jogavel":
                raise ValueError(f"variação inicial inválida {game}: {variant.problems}")
