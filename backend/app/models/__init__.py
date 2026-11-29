"""Modelos de dados. Tudo que o design pede para "modelar desde o início" (seção 9):
hierarquia responsável > aluno, turmas, consentimento, grafo-base + camada pessoal,
estado BKT por aluno/nó, questões marcadas e itens de conteúdo com confiança.
"""

from app.models.accounts import ConsentRecord, School, SessionToken, StudentProfile, User
from app.models.classes import ClassMembership, SchoolClass
from app.models.content import (
    ContentApproval,
    ContentFlag,
    ContentItem,
    CorpusPassage,
    Question,
    QuestionReview,
    QuestionSkill,
)
from app.models.engagement import EngagementEvent, MinigameSession, MinigameVariant, StudentBadge
from app.models.graph import Chapter, GraphChangeProposal, PrerequisiteEdge, Section, SkillNode
from app.models.homework import Homework, HomeworkAnswer, HomeworkItem, HomeworkTarget
from app.models.learning import (
    AnswerEvent,
    DiagnosisSession,
    MasterySnapshot,
    PlacementSession,
    StudentEdgeWeight,
    StudentNodeState,
)
from app.models.reports import AuditLog, Report
from app.models.whatsapp import WhatsAppContact, WhatsAppPairingToken
from app.models.whatsapp_events import WhatsAppInboundMessage, WhatsAppOutboundMessage
from app.models.whatsapp_conversation import WhatsAppConversation

__all__ = [
    "AnswerEvent",
    "AuditLog",
    "Chapter",
    "ClassMembership",
    "ConsentRecord",
    "ContentApproval",
    "ContentFlag",
    "ContentItem",
    "CorpusPassage",
    "DiagnosisSession",
    "EngagementEvent",
    "GraphChangeProposal",
    "Homework",
    "HomeworkAnswer",
    "HomeworkItem",
    "HomeworkTarget",
    "MasterySnapshot",
    "MinigameSession",
    "MinigameVariant",
    "PlacementSession",
    "PrerequisiteEdge",
    "Question",
    "QuestionReview",
    "QuestionSkill",
    "Report",
    "School",
    "SchoolClass",
    "Section",
    "SessionToken",
    "SkillNode",
    "StudentBadge",
    "StudentEdgeWeight",
    "StudentNodeState",
    "StudentProfile",
    "User",
    "WhatsAppContact",
    "WhatsAppPairingToken",
    "WhatsAppInboundMessage",
    "WhatsAppOutboundMessage",
    "WhatsAppConversation",
]
