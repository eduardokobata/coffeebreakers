"""Espaço reservado para o futuro agente tutor (chatbot).

Fora do escopo da PoC: amplia muito o escopo de segurança para crianças e exige
design próprio. A rota existe para a arquitetura já ter o ponto de entrada.
"""

from typing import Protocol


class TutorAgent(Protocol):
    def reply(self, student_id: str, node_id: str | None, message: str) -> str: ...


ENABLED = False
