from app.agents import mantenedor
from app.llm.base import NodeContext
from app.llm.mock import MockProvider
from app.llm.ocr import MockOcr
from app.models import DiagnosisSession, GraphChangeProposal
from app.services import graph_service


def test_repeated_deep_gaps_become_a_proposal(api, db_session):
    for sid in ("aluno-lucas", "aluno-rafa"):
        db_session.add(DiagnosisSession(student_id=sid, target_node_id="EF07MA18", trigger="erro", status="concluido",
                                        state={}, probes=[], skipped=[], gaps=["EF06MA10", "EF06MA07"], review=[]))
    db_session.commit()
    created = mantenedor.propose_from_diagnoses(db_session)
    assert [(p.prerequisite_id, p.dependent_id, p.evidence_count) for p in created] == [("EF06MA07", "EF07MA18", 2)]
    db_session.commit()
    assert mantenedor.propose_from_diagnoses(db_session) == []  # não duplica a pendente
    assert db_session.query(GraphChangeProposal).count() == 1


def test_single_student_is_not_enough(api, db_session):
    db_session.add(DiagnosisSession(student_id="aluno-lucas", target_node_id="EF07MA18", trigger="erro",
                                    status="concluido", state={}, probes=[], skipped=[], gaps=["EF06MA07"], review=[]))
    db_session.commit()
    assert mantenedor.propose_from_diagnoses(db_session) == []


def test_invalid_links_are_filtered_by_code(api, db_session):
    graph = graph_service.load(db_session).graph
    assert not mantenedor._can_add(graph, "EF07MA18", "EF06MA10")  # criaria ciclo
    assert not mantenedor._can_add(graph, "EF06MA01", "EF67LP28")  # entre disciplinas
    assert mantenedor._can_add(graph, "EF06MA07", "EF07MA18")


def test_llm_proposals_skip_existing_and_redundant_links(api, db_session):
    created = mantenedor.propose_with_llm(db_session)
    graph = graph_service.load(db_session).graph
    for p in created:
        assert p.prerequisite_id not in graph.ancestors(p.dependent_id)
        assert graph.discipline_of(p.prerequisite_id) == graph.discipline_of(p.dependent_id)
        assert p.proposed_by == "llm:mock"


def test_strengths(api, db_session):
    assert mantenedor.strengths(db_session, "aluno-bia") == []


def test_mock_structuring_and_ocr():
    items = MockProvider().structure_homework("Lista\n1. Quanto é\n2 + 2?\n2. Escolha:\na) sim\nb) não\n")
    assert items[0].stem == "Quanto é 2 + 2?" and items[0].kind == "numerica"
    assert items[1].options == ("sim", "não")
    assert MockOcr().extract("x.png", b"\x89PNG").simulated is True
    assert MockOcr().extract("x.txt", "1. Oi".encode()).text == "1. Oi"


def test_mock_link_proposals_use_grade_not_code():
    a = NodeContext("EF67LP32", "Ortografia", "", "lp", ("palavra",), "", grade=6)
    b = NodeContext("EF08LP06", "Termos", "", "lp", ("palavra",), "", grade=8)
    props = MockProvider().propose_links([a, b], set())
    assert [(p.prerequisite, p.dependent) for p in props] == [("EF67LP32", "EF08LP06")]
