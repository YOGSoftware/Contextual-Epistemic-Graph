"""Auditable, cross-cutting security threat and control contracts.

Security consumes only canonical core values and never imports constrained
domain modules. Exact generic revision references let applications attach
threats, controls, findings, incidents, and risk decisions to any module.
"""

from .assessment import accept_risk, assess_controls, record_incident, revision
from .auth import (
    AuthorizationError,
    AuthorizationPort,
    ReferenceResolver,
    SecurityAction,
)
from .domain import (
    Control,
    ControlKind,
    ControlState,
    Finding,
    FindingOutcome,
    Incident,
    IncidentStatus,
    InventoryCoverage,
    RevisionRef,
    RiskAcceptance,
    SecurityActivity,
    Severity,
    Threat,
    ThreatClass,
)
from .object import SecurityObject
from .ports import SecurityRecord, SecurityRepository
from .reference import InMemorySecurityRepository
from .uncertainty import Uncertainty

__all__ = [
    "AuthorizationError",
    "AuthorizationPort",
    "Control",
    "ControlKind",
    "ControlState",
    "Finding",
    "FindingOutcome",
    "InMemorySecurityRepository",
    "Incident",
    "IncidentStatus",
    "InventoryCoverage",
    "ReferenceResolver",
    "RevisionRef",
    "RiskAcceptance",
    "SecurityAction",
    "SecurityActivity",
    "SecurityObject",
    "SecurityRecord",
    "SecurityRepository",
    "Severity",
    "Threat",
    "ThreatClass",
    "Uncertainty",
    "accept_risk",
    "assess_controls",
    "record_incident",
    "revision",
]
