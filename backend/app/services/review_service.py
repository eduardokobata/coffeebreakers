"""Fila de revisão dos educadores (seção 5 do design).

- Itens gerados ainda não validados e itens sinalizados ("isto parece errado"):
  os mais sinalizados e mais usados vão primeiro.
- Validar um item gerado muda o rótulo para "Gerado por IA e validado por um profissional".
- Rejeitar exige justificativa por escrito; o aluno passa a ver a variante aprovada.
- O conteúdo aprovado não muda durante o protótipo: sinalizações nele são registradas
  e resolvidas com uma nota (questões erradas podem ser suspensas da seleção).
"""

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.minigames import find_game
from app.domain.selector import TRUST_LABELS, TrustLevel
from app.errors import NotFound
from app.models import (
    ContentApproval,
    ContentFlag,
    ContentItem,
    GraphChangeProposal,
    MinigameVariant,
    Question,
    User,
)
from app.models.base import utcnow
from app.services import graph_service

GENERATED = TrustLevel.GERADO_NAO_VALIDADO.value


class ReviewError(ValueError):
    pass


def _justification(text: str | None) -> str:
    if not text or len(text.strip()) < 10:
        raise ReviewError("escreva uma justificativa (pelo menos 10 caracteres)")
    return text.strip()


def _flags(db: Session) -> dict[tuple[str, str], list[ContentFlag]]:
    out: dict[tuple[str, str], list[ContentFlag]] = defaultdict(list)
    for f in db.scalars(select(ContentFlag).where(ContentFlag.resolved.is_(False)).order_by(ContentFlag.created_at)).all():
        key = ("conteudo", f.content_item_id) if f.content_item_id else ("questao", f.question_id)
        out[key].append(f)
    return out


def _flag_dict(db: Session, f: ContentFlag) -> dict:
    reporter = db.get(User, f.reported_by)
    return {"id": f.id, "reason": f.reason, "created_at": f.created_at.isoformat(),
            "reporter_role": reporter.role if reporter else None}


def _node(db: Session, node_id: str) -> dict:
    lg = graph_service.load(db)
    return {"id": node_id, "title": lg.nodes[node_id].title, "chapter": lg.graph.chapter_of(node_id).title}


def queue(db: Session) -> dict:
    flags = _flags(db)
    content_ids = {cid for kind, cid in flags if kind == "conteudo"}
    items = db.scalars(select(ContentItem).where(
        (ContentItem.trust == GENERATED) | (ContentItem.id.in_(content_ids))
    )).all()
    content = sorted(
        [
            {
                "id": i.id, "node": _node(db, i.node_id), "kind": i.kind, "variant": i.variant, "body": i.body,
                "trust": i.trust, "label": TRUST_LABELS.get(TrustLevel(i.trust), "Rejeitado"),
                "generated_by": i.generated_by, "usage_count": i.usage_count, "notes": i.notes,
                "flags": [_flag_dict(db, f) for f in flags.get(("conteudo", i.id), [])],
                "can_change": i.trust == GENERATED,
            }
            for i in items
        ],
        key=lambda x: (-len(x["flags"]), -x["usage_count"]),
    )
    questions = []
    for (kind, qid), fl in flags.items():
        if kind != "questao":
            continue
        q = db.get(Question, qid)
        questions.append({
            "id": q.id, "stem": q.stem, "options": q.options, "answer": q.answer, "status": q.status,
            "source": q.source, "skills": [_node(db, s.node_id) for s in q.skills],
            "flags": [_flag_dict(db, f) for f in fl],
        })
    questions.sort(key=lambda x: -len(x["flags"]))
    variants = db.scalars(select(MinigameVariant).where(MinigameVariant.trust == GENERATED,
                                                        MinigameVariant.status == "jogavel")
                          .order_by(MinigameVariant.play_count.desc())).all()
    minigames = [
        {"id": v.id, "template_id": v.template_id, "mode": v.mode, "level": v.level, "node": _node(db, v.node_id),
         "title": find_game(v.template_id, v.mode, v.node_id).impl.title, "params": v.params,
         "play_count": v.play_count, "generated_by": v.generated_by}
        for v in variants
    ]
    auto_rejected = [
        {"id": i.id, "node": _node(db, i.node_id), "variant": i.variant, "body": i.body, "notes": i.notes,
         "generated_by": i.generated_by}
        for i in db.scalars(select(ContentItem).where(ContentItem.trust == TrustLevel.REJEITADO.value,
                                                      ContentItem.validated_by.is_(None))).all()
    ]
    return {"content": content, "questions": questions, "minigames": minigames, "auto_rejected": auto_rejected,
            "counts": {"content": len(content), "questions": len(questions), "minigames": len(minigames)}}


def _resolve_flags(db: Session, reviewer: User, *, content_item_id: str | None = None,
                   question_id: str | None = None, note: str) -> int:
    q = select(ContentFlag).where(ContentFlag.resolved.is_(False))
    q = q.where(ContentFlag.content_item_id == content_item_id) if content_item_id else q.where(
        ContentFlag.question_id == question_id)
    rows = db.scalars(q).all()
    for f in rows:
        f.resolved, f.resolution, f.resolved_by = True, note, reviewer.id
    return len(rows)


def validate_content(db: Session, reviewer: User, item_id: str) -> dict:
    item = db.get(ContentItem, item_id)
    if item is None:
        raise NotFound("conteúdo não encontrado")
    if item.trust != GENERATED:
        raise ReviewError("só itens gerados e ainda não validados podem ser validados")
    item.trust = TrustLevel.GERADO_VALIDADO.value
    item.validated_by, item.validated_at = reviewer.id, utcnow()
    _resolve_flags(db, reviewer, content_item_id=item.id, note="Item validado por educador.")
    db.commit()
    return {"id": item.id, "trust": item.trust, "label": TRUST_LABELS[TrustLevel(item.trust)]}


def reject_content(db: Session, reviewer: User, item_id: str, justification: str | None) -> dict:
    item = db.get(ContentItem, item_id)
    if item is None:
        raise NotFound("conteúdo não encontrado")
    if item.trust != GENERATED:
        raise ReviewError("conteúdo aprovado não muda durante o protótipo; resolva a sinalização com uma nota")
    note = _justification(justification)
    item.trust = TrustLevel.REJEITADO.value
    item.notes, item.validated_by, item.validated_at = f"Rejeitado por educador: {note}", reviewer.id, utcnow()
    _resolve_flags(db, reviewer, content_item_id=item.id, note=note)
    db.commit()
    return {"id": item.id, "trust": item.trust}


def resolve_flag(db: Session, reviewer: User, flag_id: str, note: str | None) -> dict:
    flag = db.get(ContentFlag, flag_id)
    if flag is None or flag.resolved:
        raise NotFound("sinalização não encontrada")
    flag.resolved, flag.resolution, flag.resolved_by = True, _justification(note), reviewer.id
    db.commit()
    return {"id": flag.id, "resolved": True}


def suspend_question(db: Session, reviewer: User, question_id: str, justification: str | None) -> dict:
    q = db.get(Question, question_id)
    if q is None:
        raise NotFound("questão não encontrada")
    note = _justification(justification)
    q.status = "suspensa"  # sai da seleção; volta ao banco depois de corrigida pela curadoria
    _resolve_flags(db, reviewer, question_id=q.id, note=f"Questão suspensa: {note}")
    db.commit()
    return {"id": q.id, "status": q.status}


def decide_variant(db: Session, reviewer: User, variant_id: str, approve: bool, justification: str | None) -> dict:
    v = db.get(MinigameVariant, variant_id)
    if v is None:
        raise NotFound("variação não encontrada")
    if v.trust != GENERATED:
        raise ReviewError("esta variação já foi revisada")
    if approve:
        v.trust = TrustLevel.GERADO_VALIDADO.value
    else:
        v.status, v.trust, v.problems = "rejeitado", TrustLevel.REJEITADO.value, _justification(justification)
    db.commit()
    return {"id": v.id, "status": v.status, "trust": v.trust}


# --- pacotes por nó ------------------------------------------------------------------

def packages(db: Session) -> list[dict]:
    lg = graph_service.load(db)
    coverage = graph_service.coverage_report(db)
    latest: dict[str, ContentApproval] = {}
    for a in db.scalars(select(ContentApproval).order_by(ContentApproval.created_at)).all():
        latest[a.node_id] = a
    trust_counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for i in db.scalars(select(ContentItem)).all():
        trust_counts[i.node_id][i.trust] += 1
    open_flags = defaultdict(int)
    for f in db.scalars(select(ContentFlag).where(ContentFlag.resolved.is_(False), ContentFlag.content_item_id.is_not(None))).all():
        open_flags[db.get(ContentItem, f.content_item_id).node_id] += 1
    return [
        {
            "node": _node(db, n), "discipline": lg.graph.discipline_of(n), "mapping_status": lg.nodes[n].mapping_status,
            "status": latest[n].status if n in latest else "pendente",
            "justification": latest[n].justification if n in latest else None,
            "coverage": coverage[n], "content": dict(trust_counts[n]), "open_flags": open_flags[n],
        }
        for n in lg.graph.topological_order()
    ]


def decide_package(db: Session, reviewer: User, node_id: str, status: str, justification: str | None) -> dict:
    if node_id not in graph_service.load(db).nodes:
        raise NotFound("habilidade não encontrada")
    if status not in ("aprovado", "rejeitado"):
        raise ReviewError("status deve ser aprovado ou rejeitado")
    note = _justification(justification) if status == "rejeitado" else (justification or None)
    db.add(ContentApproval(node_id=node_id, status=status, justification=note, reviewer_id=reviewer.id))
    db.commit()
    return {"node_id": node_id, "status": status}


# --- propostas do mantenedor do grafo ---------------------------------------------------

def proposals(db: Session) -> list[dict]:
    lg = graph_service.load(db)
    rows = db.scalars(select(GraphChangeProposal).order_by(GraphChangeProposal.status.desc(),
                                                           GraphChangeProposal.evidence_count.desc())).all()
    return [
        {"id": p.id, "kind": p.kind, "prerequisite": _node(db, p.prerequisite_id), "dependent": _node(db, p.dependent_id),
         "cross_chapter": lg.graph.chapter_of(p.prerequisite_id).id != lg.graph.chapter_of(p.dependent_id).id,
         "rationale": p.rationale, "evidence_count": p.evidence_count, "proposed_by": p.proposed_by,
         "status": p.status, "review_note": p.review_note, "applied": p.applied}
        for p in rows
    ]


def decide_proposal(db: Session, reviewer: User, proposal_id: str, status: str, note: str | None) -> dict:
    p = db.get(GraphChangeProposal, proposal_id)
    if p is None:
        raise NotFound("proposta não encontrada")
    if p.status != "pendente":
        raise ReviewError("esta proposta já foi decidida")
    if status not in ("aprovada", "rejeitada"):
        raise ReviewError("status deve ser aprovada ou rejeitada")
    p.status = status
    p.review_note = _justification(note) if status == "rejeitada" else note
    p.reviewed_by = reviewer.id
    p.applied = False  # o grafo-base fica fixo durante o protótipo
    db.commit()
    return {"id": p.id, "status": p.status, "applied": p.applied}
