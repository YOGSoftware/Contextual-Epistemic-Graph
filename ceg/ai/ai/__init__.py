"""Auditable, citation-gated AI proposals for human workflows.

AI consumes exact retrieval plus novelty/validation task records. It preserves
model and tool versions, sources, context, uncertainty, safety findings, and
provenance while never determining truth or validation status.
"""

from .domain import (
    AIAction,
    AIProposal,
    CitationRelation,
    CitationTrace,
    ModelRun,
    ProposalStatus,
    RunStatus,
    SafetyCategory,
    SafetyFinding,
    SafetySeverity,
    SafetySource,
    TaskInput,
)
from .errors import AuthorizationError
from .object import AIObject
from .ports import (
    AIRecord,
    AIRepository,
    AuthorizationPort,
    ProvenanceResolver,
)
from .reference import InMemoryAIRepository
from .uncertainty import Uncertainty
from .workflow import build_proposal, content_digest

__all__ = [
    "AIAction",
    "AIObject",
    "AIProposal",
    "AIRecord",
    "AIRepository",
    "AuthorizationError",
    "AuthorizationPort",
    "CitationRelation",
    "CitationTrace",
    "InMemoryAIRepository",
    "ModelRun",
    "ProposalStatus",
    "ProvenanceResolver",
    "RunStatus",
    "SafetyCategory",
    "SafetyFinding",
    "SafetySeverity",
    "SafetySource",
    "TaskInput",
    "Uncertainty",
    "build_proposal",
    "content_digest",
]
