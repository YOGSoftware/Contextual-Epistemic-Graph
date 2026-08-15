"""Relation kinds for the CEG core module.

The canonical classification set is drawn from docs/EXAMPLES.md ("allowed
classifications"). These are the stable relation labels downstream modules
(reasoning, novelty, validation) emit when comparing claims, contexts, models,
and evidence. `UNRESOLVED` and `UNDERSPECIFIED` are valid classifications:
CEG abstains rather than guessing a truth value ("unknown is valid").
"""

from __future__ import annotations

from enum import Enum

__all__ = ["RelationKind"]


class RelationKind(Enum):
    """Stable relation classifications between CEG objects."""

    # exact duplicate: same proposition/context/source
    DUPLICATES = "duplicates"
    # semantic paraphrase: equivalent meaning, different wording
    PARAPHRASE = "paraphrase"
    # candidate entailed by accepted premises under the same logic
    LEMMA = "lemma"
    # new proposition (theorem claim) or independent derivation
    NOVEL_CLAIM = "novel_claim"
    NEW_PROOF = "new_proof"
    # narrower applicability from context refinement
    REFINEMENT = "refinement"
    NEW_CONTEXT = "new_context"
    # true logical incompatibility (aligned meaning/context/time)
    CONTRADICTION = "contradiction"
    # apparent contradiction: same words, different reference frame
    CONTEXT_MISMATCH = "context_mismatch"
    # model relationship with a validity domain (e.g. Newtonian/relativistic)
    APPROXIMATES = "approximates"
    # compatible claims under distinct contexts (temporal, jurisdictional)
    COMPATIBLE = "compatible"
    # competing models, same observations, different predictions
    COMPETING = "competing"
    # historical/other uncertainty: competing claims, unresolved states
    UNRESOLVED = "unresolved"
    # missing definitions -> abstention, never a guessed truth value
    UNDERSPECIFIED = "underspecified"
    # framework-attributed metaphysical position (not a universal scalar)
    ATTRIBUTED = "attributed"
    # fabricated/forged artifact: quarantined, rejected validation
    QUARANTINED = "quarantined"
