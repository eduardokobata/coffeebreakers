"""Rastreamento Bayesiano de Conhecimento (BKT) por aluno e por nó.

Modelo padrão de 4 parâmetros (p_init, p_learn, p_slip, p_guess), sem
esquecimento (fora do escopo da PoC). Para questões multi-habilidade a
atualização de cada nó é interpolada pelo peso normalizado da habilidade:

    p_novo = p + w * (p_bkt - p)

com w = 1 para uma questão de habilidade única (BKT clássico).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum

from app.domain.weights import SkillTag, normalize

# Estimativas de baixa confiança (vindas do nivelamento) se corrigem mais rápido
# nas primeiras respostas reais.
LOW_CONFIDENCE_GAIN = 1.5
LOW_CONFIDENCE_OBSERVATIONS = 3

# Velocidade e reflexos acrescentam ruído: o resultado do minijogo conta muito menos
# que uma questão (as questões embutidas no jogo contam normalmente).
GAME_RESULT_FACTOR = 0.2

# Mantém a probabilidade longe de 0 e 1 para que sempre haja como corrigir.
P_MIN = 0.001
P_MAX = 0.999


class Confidence(str, Enum):
    BAIXA = "baixa"
    NORMAL = "normal"


class EvidenceSource(str, Enum):
    QUESTAO = "questao"
    MINIJOGO_RESULTADO = "minijogo_resultado"


@dataclass(frozen=True)
class BKTParams:
    p_init: float = 0.2
    p_learn: float = 0.15
    p_slip: float = 0.1
    p_guess: float = 0.2

    def __post_init__(self) -> None:
        for name in ("p_init", "p_learn", "p_slip", "p_guess"):
            value = getattr(self, name)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} deve estar entre 0 e 1 (recebido {value})")
        # Com slip/guess >= 0,5 acertar deixaria de ser evidência de domínio.
        if self.p_slip >= 0.5 or self.p_guess >= 0.5:
            raise ValueError("p_slip e p_guess devem ser < 0,5")


def _clamp(p: float) -> float:
    return min(P_MAX, max(P_MIN, p))


def posterior(p: float, correct: bool, params: BKTParams) -> float:
    """P(sabe | resposta observada), sem a transição de aprendizado."""
    if correct:
        known = p * (1 - params.p_slip)
        unknown = (1 - p) * params.p_guess
    else:
        known = p * params.p_slip
        unknown = (1 - p) * (1 - params.p_guess)
    return known / (known + unknown)


def bkt_step(p: float, correct: bool, params: BKTParams) -> float:
    """Posterior seguido da chance de aprender com a oportunidade de prática."""
    post = posterior(p, correct, params)
    return post + (1 - post) * params.p_learn


def weighted_update(p: float, correct: bool, params: BKTParams, weight: float = 1.0) -> float:
    """Interpola em direção ao passo do BKT; peso > 1 (até LOW_CONFIDENCE_GAIN) extrapola,
    usado para corrigir mais rápido estimativas de baixa confiança."""
    if not 0.0 <= weight <= LOW_CONFIDENCE_GAIN:
        raise ValueError(f"peso efetivo deve estar entre 0 e {LOW_CONFIDENCE_GAIN}")
    target = bkt_step(p, correct, params)
    return _clamp(p + weight * (target - p))


@dataclass(frozen=True)
class MasteryEstimate:
    p: float
    confidence: Confidence = Confidence.NORMAL
    observations: int = 0
    provisional: bool = False  # concluído pelo nivelamento, ainda não confirmado por aulas reais

    @classmethod
    def initial(cls, params: BKTParams) -> "MasteryEstimate":
        return cls(p=params.p_init)


def update_estimate(
    estimate: MasteryEstimate,
    correct: bool,
    params: BKTParams,
    weight: float = 1.0,
    source: EvidenceSource = EvidenceSource.QUESTAO,
) -> MasteryEstimate:
    effective = weight
    if source == EvidenceSource.MINIJOGO_RESULTADO:
        effective *= GAME_RESULT_FACTOR
    if estimate.confidence == Confidence.BAIXA:
        effective *= LOW_CONFIDENCE_GAIN

    new_p = weighted_update(estimate.p, correct, params, effective)
    observations = estimate.observations + 1
    confidence = estimate.confidence
    provisional = estimate.provisional
    if confidence == Confidence.BAIXA and observations >= LOW_CONFIDENCE_OBSERVATIONS:
        confidence = Confidence.NORMAL
        provisional = False  # as respostas reais confirmaram ou reduziram a estimativa
    return replace(
        estimate, p=new_p, observations=observations, confidence=confidence, provisional=provisional
    )


def apply_answer(
    estimates: Mapping[str, MasteryEstimate],
    tags: Sequence[SkillTag],
    correct: bool,
    params_by_node: Mapping[str, BKTParams],
    source: EvidenceSource = EvidenceSource.QUESTAO,
) -> dict[str, MasteryEstimate]:
    """Atualiza todos os nós marcados numa questão, cada um pelo seu peso normalizado.

    Devolve apenas os nós alterados.
    """
    updated: dict[str, MasteryEstimate] = {}
    for node_id, share in normalize(tags).items():
        params = params_by_node.get(node_id, BKTParams())
        current = estimates.get(node_id) or MasteryEstimate.initial(params)
        updated[node_id] = update_estimate(current, correct, params, share, source)
    return updated
