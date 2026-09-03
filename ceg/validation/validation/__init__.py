"""CEG human validation workflow.

Validation preserves versioned submissions, independent reviews, dissent,
appeals, uncertainty, and provenance. Its outcomes are procedural records, not
truth labels or stake/credential-weighted votes [MILLER-ETAL-2005].
"""

from .domain import (
    AggregationPolicy,
    Appeal,
    AppealGround,
    Assignment,
    AssignmentStatus,
    ConflictKind,
    Outcome,
    OutcomeStatus,
    PreScreenFlag,
    PreScreenStatus,
    Review,
    ReviewVerdict,
    RevisionRef,
    Submission,
    ValidationAction,
    WorkflowActivity,
)
from .errors import AuthorizationError, InvalidTransitionError
from .object import ValidationObject
from .ports import AuthorizationPort, ProvenanceResolver, ValidationRepository
from .reference import InMemoryValidationRepository
from .uncertainty import Uncertainty
from .workflow import aggregate, assign, file_appeal, record_review, reevaluate, submit

__all__ = [
    "AggregationPolicy",
    "Appeal",
    "AppealGround",
    "Assignment",
    "AssignmentStatus",
    "AuthorizationError",
    "AuthorizationPort",
    "ConflictKind",
    "InMemoryValidationRepository",
    "InvalidTransitionError",
    "Outcome",
    "OutcomeStatus",
    "PreScreenFlag",
    "PreScreenStatus",
    "ProvenanceResolver",
    "Review",
    "ReviewVerdict",
    "RevisionRef",
    "Submission",
    "Uncertainty",
    "ValidationAction",
    "ValidationObject",
    "ValidationRepository",
    "WorkflowActivity",
    "aggregate",
    "assign",
    "file_appeal",
    "record_review",
    "reevaluate",
    "submit",
]
