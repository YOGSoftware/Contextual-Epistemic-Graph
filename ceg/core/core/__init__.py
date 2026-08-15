"""CEG core module.

Owns stable identifiers, versions, and epistemic-state value types.

This module is the dependency root of the CEG repository: every other domain
module consumes these value types, and core imports no downstream module and
no economics. See docs/MODULE_MAP.md and ceg/core/AGENTS.md.
"""

from .epistemic import (
    Acceptability,
    ArgumentState,
    CategoricalState,
    EpistemicKind,
    EpistemicState,
    IntervalState,
    ProbabilisticState,
    TruthValue,
    UnresolvedState,
)
from .errors import (
    AdversarialInputError,
    AmbiguityError,
    CoreError,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    StaleVersionError,
    UnsupportedSemanticsError,
)
from .ids import Id, IdKind
from .provenance import ProvenanceRef
from .relations import RelationKind
from .version import Version, Versioned

__all__ = [
    "Acceptability",
    "AdversarialInputError",
    "AmbiguityError",
    "ArgumentState",
    "CategoricalState",
    "CoreError",
    "EpistemicKind",
    "EpistemicState",
    "Id",
    "IdKind",
    "IntervalState",
    "MalformedInputError",
    "MissingProvenanceError",
    "ProbabilisticState",
    "ProvenanceRef",
    "RelationKind",
    "ResourceLimitError",
    "StaleVersionError",
    "TruthValue",
    "UnresolvedState",
    "UnsupportedSemanticsError",
    "Version",
    "Versioned",
]
