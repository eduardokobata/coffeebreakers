"""Seletor de conteúdo (parte com LLM) e fila de sinalizações.

Explicações são geradas uma vez por nó e variante e servem a todos os alunos.
Todo texto gerado passa pela verificação (contas + ancoragem); se falhar, fica
guardado como rejeitado (não é regerado) e o aluno vê a variante aprovada.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.grounding import verify_generated
from app.domain.selector import TRUST_LABELS, ContentCandidate, ExplanationVariant, TrustLevel, choose_content
from app.errors import NotFound
from app.llm import LLMUnavailable, get_provider
from app.llm.base import NodeContext
from app.models import ContentFlag, ContentItem, CorpusPassage, Question
from app.services import graph_service

EXPLANATION = "explicacao"


def label(trust: str) -> str:
    return TRUST_LABELS.get(TrustLevel(trust), "")


def item_dict(item: ContentItem, requested: str | None = None) -> dict:
    return {
        "id": item.id,
        "node_id": item.node_id,
        "kind": item.kind,
        "variant": item.variant,
        "requested_variant": requested,
        "fallback": requested is not None and item.variant != requested,
        "body": item.body,
        "trust": item.trust,
        "label": label(item.trust),
        "generated_by": item.generated_by,
    }


def _items(db: Session, node_id: str, kind: str = EXPLANATION) -> list[ContentItem]:
    return list(db.scalars(select(ContentItem).where(ContentItem.node_id == node_id, ContentItem.kind == kind)).all())


def node_context(db: Session, node_id: str) -> NodeContext:
    lg = graph_service.load(db)
    node = lg.nodes[node_id]
    approved = next(
        (i for i in _items(db, node_id) if i.variant == "padrao" and i.trust == TrustLevel.APROVADO), None
    )
    example = next((i for i in _items(db, node_id, "exemplo_resolvido") if i.trust == TrustLevel.APROVADO), None)
    corpus = db.scalars(select(CorpusPassage).where(CorpusPassage.node_id == node_id)).all()
    terms = tuple(t for passage in corpus for t in passage.terms)
    return NodeContext(
        node_id=node_id, title=node.title, description=node.description,
        discipline=lg.graph.discipline_of(node_id), terms=terms,
        approved_text=approved.body if approved else node.description,
        example=example.body if example else None,
        grade=node.grade,
    )


def _generate(db: Session, node_id: str, variant: str) -> ContentItem | None:
    provider = get_provider()
    ctx = node_context(db, node_id)
    try:
        text = provider.generate_explanation(ctx, variant)
    except LLMUnavailable:
        return None  # nada é guardado: tenta de novo depois; o aluno vê a variante aprovada
    check = verify_generated(text, set(ctx.terms))
    item = ContentItem(
        node_id=node_id, kind=EXPLANATION, variant=variant, body=text,
        trust=TrustLevel.GERADO_NAO_VALIDADO.value if check.ok else TrustLevel.REJEITADO.value,
        generated_by=f"llm:{provider.name}",
        notes=None if check.ok else "; ".join(check.problems),
    )
    db.add(item)
    db.flush()
    return item


def explanation(db: Session, node_id: str, variant: str) -> dict:
    variant = ExplanationVariant(variant).value
    if node_id not in graph_service.load(db).nodes:
        raise NotFound(f"habilidade não encontrada: {node_id}")
    items = _items(db, node_id)
    if not any(i.variant == variant for i in items):  # nunca gerado: gera uma vez para todos
        generated = _generate(db, node_id, variant)
        if generated is not None:
            items.append(generated)
    chosen = choose_content(
        [ContentCandidate(i.id, ExplanationVariant(i.variant), TrustLevel(i.trust)) for i in items if i.variant],
        ExplanationVariant(variant),
    )
    item = next(i for i in items if i.id == chosen.id)
    item.usage_count += 1
    db.commit()
    return item_dict(item, requested=variant)


def worked_example(db: Session, node_id: str) -> dict | None:
    items = [i for i in _items(db, node_id, "exemplo_resolvido") if i.trust != TrustLevel.REJEITADO]
    return item_dict(items[0]) if items else None


def flag(db: Session, user_id: str, content_item_id: str | None, question_id: str | None, reason: str | None) -> dict:
    if not content_item_id and not question_id:
        raise ValueError("informe o conteúdo ou a questão")
    if content_item_id and db.get(ContentItem, content_item_id) is None:
        raise NotFound("conteúdo não encontrado")
    if question_id and db.get(Question, question_id) is None:
        raise NotFound("questão não encontrada")
    row = ContentFlag(content_item_id=content_item_id, question_id=question_id, reported_by=user_id, reason=reason)
    db.add(row)
    db.commit()
    return {"id": row.id, "message": "Obrigado! Um educador vai revisar este item."}
