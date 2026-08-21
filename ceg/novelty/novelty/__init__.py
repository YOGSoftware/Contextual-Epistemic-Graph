"""CEG novelty module.

Owns multi-stage comparison and abstaining novelty classification of proposed
claims against prior claims. Consumes only core (stable identifiers, versions,
provenance refs, typed failures) and context (scoping comparison); its
auditable, versioned results are consumed by validation and AI. See
ceg/novelty/AGENTS.md and docs/MODULE_MAP.md.

Domain objects: Candidate, Comparison, NoveltyClass, NoveltyAssessment.
Behavior: a deterministic two-stage comparison baseline (context scoping then
exact proposition identity) and an abstaining classification (:func:`assess_novelty`)
under a distinct NoveltyActivity. Semantic paraphrase, entailment (lemma),
logical contradiction, and approximation classification remain open benchmark
targets (docs/EXAMPLES.md are fixtures, not established behavior).
Concrete persistence/storage adapters are owned by the `storage` module.
"""

from .candidate import Candidate
from .classify import (
    NoveltyActivity,
    NoveltyAssessment,
    NoveltyClass,
    assess_novelty,
)
from .comparison import Comparison, ComparisonRelation, compare
from .object import NoveltyObject
from .port import NoveltyAssessmentRepository
from .uncertainty import Uncertainty

__all__ = [
    "Candidate",
    "Comparison",
    "ComparisonRelation",
    "NoveltyActivity",
    "NoveltyAssessment",
    "NoveltyAssessmentRepository",
    "NoveltyClass",
    "NoveltyObject",
    "Uncertainty",
    "assess_novelty",
    "compare",
]
