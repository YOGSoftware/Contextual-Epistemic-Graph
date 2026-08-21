"""CEG context module.

Owns structured applicability conditions and context comparison. Consumes
core (stable identifiers, versions, provenance refs, typed failures) and
ontology (canonical properties and terms); its
auditable, versioned results are consumed by reasoning, novelty, and validation.
See ceg/context/AGENTS.md and docs/MODULE_MAP.md.

Domain objects: Context, Dimension, CompatibilityResult, Definition.
Behavior: immutable semantic value records plus deterministic context
comparison (:class:`CompatibilityResult` via :func:`compare_contexts`), with a
distinct :class:`ComparisonActivity` carrying method/version/provenance/time.
Concrete persistence/storage adapters are owned by the `storage` module.
"""

from .comparison import (
    ComparisonActivity,
    CompatibilityResult,
    ContextRelation,
    compare_contexts,
)
from .context_ import Context
from .definition import Definition
from .dimension import Dimension
from .object import ContextObject
from .uncertainty import Uncertainty

__all__ = [
    "ComparisonActivity",
    "CompatibilityResult",
    "Context",
    "ContextObject",
    "ContextRelation",
    "Definition",
    "Dimension",
    "Uncertainty",
    "compare_contexts",
]
