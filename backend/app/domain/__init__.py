"""Regras de negócio determinísticas, sem banco e sem LLM.

Tudo aqui é puro (entradas -> saídas) para poder ser testado isoladamente.
"""

# Limites definidos no documento de design (seção 4)
APPROVAL_THRESHOLD = 0.8
REMEDIATION_THRESHOLD = 0.5
