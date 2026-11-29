import pytest

from app import llm
from app.config import get_settings
from app.domain.graph import Chapter, Edge, KnowledgeGraph, Node, Section


@pytest.fixture(autouse=True, scope="session")
def _offline_llm():
    """A suíte nunca chama um provedor real, mesmo com LLM_PROVIDER=gemini/anthropic no .env."""
    settings = get_settings()
    saved = settings.llm_provider, settings.ocr_provider
    settings.llm_provider, settings.ocr_provider = "mock", "mock"
    llm.set_provider(None)
    yield
    settings.llm_provider, settings.ocr_provider = saved
    llm.set_provider(None)


MA = "matematica"
LP = "lingua_portuguesa"


def build_doc_graph() -> KnowledgeGraph:
    """Grafo de exemplo da seção 3 do design (Matemática 6º/7º) + um capítulo de LP.

    Números                          Álgebra
      Sistema decimal: EF06MA01 ───────────▶ Linguagem algébrica: EF07MA13
             │                                        │
      Frações: EF06MA07                               ▼
             │                         Equações: EF07MA18 (alvo)
             ▼                                        ▲
      Frações: EF06MA10 ──────────────────────────────┘
    """
    chapters = [
        Chapter("MA-NUM", MA, "Números", 1),
        Chapter("MA-ALG", MA, "Álgebra", 2),
        Chapter("LP-LEI", LP, "Leitura", 1),
    ]
    sections = [
        Section("MA-NUM-DEC", "MA-NUM", "Sistema de numeração decimal", 1),
        Section("MA-NUM-FRA", "MA-NUM", "Frações", 2),
        Section("MA-ALG-LIN", "MA-ALG", "Linguagem algébrica", 1),
        Section("MA-ALG-EQ", "MA-ALG", "Equações", 2),
        Section("LP-LEI-REC", "LP-LEI", "Reconstrução da textualidade", 1),
    ]
    nodes = [
        Node("EF06MA01", "MA-NUM-DEC", "Ler e comparar decimais", 6, 1),
        Node("EF06MA07", "MA-NUM-FRA", "Comparar e ordenar frações", 6, 1),
        Node("EF06MA10", "MA-NUM-FRA", "Somar e subtrair frações", 6, 2),
        Node("EF07MA13", "MA-ALG-LIN", "Usar variável e incógnita", 7, 1),
        Node("EF07MA18", "MA-ALG-EQ", "Resolver equações do 1º grau", 7, 1),
        Node("EF67LP01", "LP-LEI-REC", "Identificar a ideia central de um texto", 6, 1),
        Node("EF69LP03", "LP-LEI-REC", "Identificar tese e argumentos", 7, 2),
    ]
    edges = [
        Edge("EF06MA01", "EF06MA07"),
        Edge("EF06MA07", "EF06MA10"),
        Edge("EF06MA01", "EF07MA13"),  # entre capítulos
        Edge("EF07MA13", "EF07MA18"),
        Edge("EF06MA10", "EF07MA18"),  # entre capítulos
        Edge("EF67LP01", "EF69LP03"),
    ]
    return KnowledgeGraph.build(chapters, sections, nodes, edges)


@pytest.fixture
def doc_graph() -> KnowledgeGraph:
    return build_doc_graph()
