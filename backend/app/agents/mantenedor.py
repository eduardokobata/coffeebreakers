"""Agente mantenedor do grafo (código).

Mantém a camada pessoal de cada aluno: quando o diagnóstico descobre que um
pré-requisito explicava o erro, o vínculo pré-requisito -> nó fica mais pesado
para aquele aluno e passa a ser investigado primeiro da próxima vez.
O grafo-base não muda; propostas para ele ficam pendentes de revisão (marco 5).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import StudentEdgeWeight

EDGE_REINFORCEMENT = 0.5
MAX_EDGE_WEIGHT = 5.0


def edge_weights(db: Session, student_id: str) -> dict[tuple[str, str], float]:
    rows = db.scalars(select(StudentEdgeWeight).where(StudentEdgeWeight.student_id == student_id)).all()
    return {(r.prerequisite_id, r.dependent_id): r.weight for r in rows}


def reinforce(db: Session, student_id: str, gap_edges: list[tuple[str, str]]) -> None:
    for prereq, dependent in gap_edges:
        row = db.get(StudentEdgeWeight, (student_id, prereq, dependent))
        if row is None:
            row = StudentEdgeWeight(student_id=student_id, prerequisite_id=prereq, dependent_id=dependent, weight=1.0)
            db.add(row)
        row.weight = min(MAX_EDGE_WEIGHT, row.weight + EDGE_REINFORCEMENT)


# --- propostas para o grafo-base (nunca aplicadas na PoC) ----------------------------

MIN_STUDENTS_FOR_PROPOSAL = 2
STRENGTH_THRESHOLD = 0.8


def strengths(db: Session, student_id: str) -> list[str]:
    """Pontos fortes da camada pessoal: capítulos com domínio médio alto."""
    from app.services import learning

    return [ch for ch, m in sorted(learning.chapter_masteries(db, student_id).items(), key=lambda kv: -kv[1])
            if m >= STRENGTH_THRESHOLD]


def _can_add(graph, prereq: str, dependent: str) -> bool:
    """Um vínculo novo só vale dentro da disciplina e sem criar ciclo."""
    if prereq == dependent or graph.discipline_of(prereq) != graph.discipline_of(dependent):
        return False
    return dependent not in graph.ancestors(prereq) and prereq not in graph.prerequisites(dependent)


def _pending(db: Session) -> set[tuple[str, str]]:
    from app.models import GraphChangeProposal

    return {(p.prerequisite_id, p.dependent_id)
            for p in db.scalars(select(GraphChangeProposal).where(GraphChangeProposal.status == "pendente")).all()}


def propose_from_diagnoses(db: Session, min_students: int = MIN_STUDENTS_FOR_PROPOSAL) -> list:
    """Lacuna achada a 2+ níveis do nó em vários alunos -> propõe vínculo direto lacuna -> nó."""
    from app.models import DiagnosisSession, GraphChangeProposal
    from app.services import graph_service

    graph = graph_service.load(db).graph
    evidence: dict[tuple[str, str], set[str]] = {}
    for s in db.scalars(select(DiagnosisSession)).all():
        for gap in s.gaps:
            if gap not in graph.prerequisites(s.target_node_id):
                evidence.setdefault((gap, s.target_node_id), set()).add(s.student_id)
    pending = _pending(db)
    created = []
    for (gap, target), students in sorted(evidence.items()):
        if len(students) < min_students or (gap, target) in pending or not _can_add(graph, gap, target):
            continue
        p = GraphChangeProposal(
            kind="adicionar_vinculo", prerequisite_id=gap, dependent_id=target, proposed_by="mantenedor_grafo",
            evidence_count=len(students),
            rationale=(f"Em {len(students)} alunos, o diagnóstico de “{graph.nodes[target].title}” só achou a "
                       f"lacuna em “{graph.nodes[gap].title}”, dois ou mais níveis abaixo. Um vínculo direto "
                       f"faria o diagnóstico chegar lá mais rápido."),
        )
        db.add(p)
        created.append(p)
    return created


def propose_with_llm(db: Session) -> list:
    """Primeiras propostas de vínculos pelo LLM; o código descarta as inválidas (ciclo, entre disciplinas)."""
    from app.llm import LLMUnavailable, get_provider
    from app.models import GraphChangeProposal
    from app.services import content_service, graph_service

    lg = graph_service.load(db)
    provider = get_provider()
    contexts = [content_service.node_context(db, n) for n in lg.graph.topological_order()]
    existing = {(e.prerequisite, e.dependent) for e in lg.graph.edges} | _pending(db)
    created = []
    try:
        suggestions = provider.propose_links(contexts, existing)
    except LLMUnavailable:
        return []
    for prop in suggestions:
        redundant = prop.prerequisite in lg.graph.ancestors(prop.dependent)  # já há um caminho
        if redundant or not _can_add(lg.graph, prop.prerequisite, prop.dependent):
            continue
        p = GraphChangeProposal(kind="adicionar_vinculo", prerequisite_id=prop.prerequisite,
                                dependent_id=prop.dependent, proposed_by=f"llm:{provider.name}",
                                rationale=prop.rationale, evidence_count=0)
        db.add(p)
        created.append(p)
    return created


def run_proposals(db: Session) -> dict:
    from_diag = propose_from_diagnoses(db)
    from_llm = propose_with_llm(db)
    db.commit()
    return {"from_diagnoses": len(from_diag), "from_llm": len(from_llm)}
