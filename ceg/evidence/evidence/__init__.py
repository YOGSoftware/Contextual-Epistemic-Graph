"""CEG evidence module.

Owns observations, evidential artifacts, source dependence, and assessments.
Consumes only core (stable identifiers, versions, provenance refs, typed
failures); its auditable, versioned records and results are consumed by
reasoning and validation. See ceg/evidence/AGENTS.md and docs/MODULE_MAP.md.

Domain objects: Observation, Evidence, SourceLink, EvidenceAssessment.
Behavior: immutable semantic value records plus deterministic assessments —
:func:`assess_evidence` (evidential bearing of one item on a claim, abstaining
``UNKNOWN``) and :func:`assess_dependence` (source dependence of a set, avoiding
double-counting dependent evidence [DONG-ETAL-2009]). Concrete persistence
adapters are owned by the `storage` module.
"""

from .assessment import (
    EvidenceActivity,
    EvidenceAssessment,
    EvidenceBearing,
    assess_evidence,
)
from .dependence import (
    DependenceAssessment,
    DependenceRelation,
    assess_dependence,
)
from .evidence_ import Evidence, EvidenceDirection
from .object import EvidenceObject
from .observation import Observation
from .source_link import SourceLink
from .uncertainty import Uncertainty

__all__ = [
    "DependenceAssessment",
    "DependenceRelation",
    "Evidence",
    "EvidenceActivity",
    "EvidenceAssessment",
    "EvidenceBearing",
    "EvidenceDirection",
    "EvidenceObject",
    "Observation",
    "SourceLink",
    "Uncertainty",
    "assess_dependence",
    "assess_evidence",
]
