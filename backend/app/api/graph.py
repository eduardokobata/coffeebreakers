from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import current_user
from app.db import get_db
from app.errors import NotFound
from app.services import graph_service

router = APIRouter(prefix="/api/grafo", tags=["grafo BNCC"], dependencies=[Depends(current_user)])


def _check_discipline(discipline: str) -> None:
    if discipline not in graph_service.DISCIPLINES:
        raise NotFound(f"disciplina desconhecida: {discipline}")


@router.get("/disciplinas")
def disciplines(db: Session = Depends(get_db)) -> list[dict]:
    lg = graph_service.load(db)
    return [
        {"id": d, "title": graph_service.DISCIPLINES[d], "chapters": [c.title for c in lg.graph.chapters_in(d)],
         "nodes": len(lg.graph.nodes_in(d))}
        for d in lg.graph.disciplines()
    ]


@router.get("/{discipline}/arvore")
def tree(discipline: str, db: Session = Depends(get_db)) -> list[dict]:
    """Grafo-base exibido como árvores aninhadas (Capítulo > Seção > Nó), com os pré-requisitos de cada nó."""
    _check_discipline(discipline)
    return graph_service.tree(graph_service.load(db), discipline, db)


@router.get("/nos/{node_id}")
def node(node_id: str, db: Session = Depends(get_db)) -> dict:
    lg = graph_service.load(db)
    if node_id not in lg.nodes:
        raise NotFound(f"habilidade não encontrada: {node_id}")
    return graph_service.node_dict(lg, node_id)


@router.get("/cobertura")
def coverage(db: Session = Depends(get_db)) -> dict:
    """Regra de cobertura: um nó só é lançado com questões em pelo menos 3 níveis de dificuldade."""
    report = graph_service.coverage_report(db)
    return {"nodes": report, "launchable": sum(1 for r in report.values() if r["launchable"]), "total": len(report)}
