"""Context comparison: structured applicability alignment.

The context module owns whether two contexts are jointly scoped. Comparison is
deterministic over immutable inputs: a distinct :class:`ComparisonActivity`
carries the method/version/provenance/time, and :func:`compare_contexts`
returns a :class:`CompatibilityResult` naming the two contexts, the relation,
the differing dimension keys, and the narrower context when one is a refinement.

Relation semantics (a CEG baseline decision, not hard-coded example behavior):

- ``COMPATIBLE``: the two contexts agree on every shared applicability axis and
  scope the same conditions (or an ambiguous overlap with no conflict).
- ``REFINEMENT``: one context is a strict narrower applicability of the other;
  the result's ``refinement`` field names the narrower context.
- ``CONTEXT_MISMATCH``: a shared applicability axis has differing values and is
  interpretable (a definition is present on one side); the contexts are not
  jointly scoped.
- ``UNDERSPECIFIED``: a differing shared axis lacks a definition on either side,
  or a context has no applicability dimensions; comparison abstains rather than
  guessing ("unknown is valid").

Whether a specific axis (e.g. time or jurisdiction) tolerates differing values
as *compatible versioned claims* is a downstream reasoning/novelty question and
an open benchmark target (docs/ROADMAP.md Phase 3 "false-conflict"); this
baseline reports differing shared axes as ``CONTEXT_MISMATCH`` and carries the
differing keys so downstream can decide.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from .context_ import Context
from .object import ContextObject
from .uncertainty import Uncertainty

__all__ = [
    "ComparisonActivity",
    "CompatibilityResult",
    "ContextRelation",
    "compare_contexts",
]

MAX_METHOD_LENGTH = 256
MAX_MISMATCHED = 1_024


class ContextRelation(Enum):
    """Stable relations between two contexts (subset of CEG relation labels)."""

    COMPATIBLE = "compatible"
    REFINEMENT = "refinement"
    CONTEXT_MISMATCH = "context_mismatch"
    UNDERSPECIFIED = "underspecified"

    # UNKNOWN is reserved for unsupported/undetermined semantics; the baseline
    # comparator abstains via UNDERSPECIFIED and never emits UNKNOWN.


@dataclass(frozen=True, kw_only=True)
class ComparisonActivity(ContextObject):
    """The distinct activity that performs one context comparison."""

    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                f"ComparisonActivity.id must be an ACTIVITY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                f"ComparisonActivity.method must be a non-empty str, "
                f"got {self.method!r}"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"ComparisonActivity.method exceeds {MAX_METHOD_LENGTH} chars"
            )


@dataclass(frozen=True, kw_only=True)
class CompatibilityResult(ContextObject):
    """The auditable outcome of comparing two contexts.

    ``left``/``right`` name the two contexts compared; ``relation`` is the
    classification; ``mismatched`` lists the dimension keys whose values differ
    between the two contexts (empty unless a mismatch); ``refinement`` names the
    narrower context when ``relation`` is ``REFINEMENT``; ``activity`` names the
    comparison activity; ``method`` is the comparison method label.
    """

    left: Id
    left_version: Version
    right: Id
    right_version: Version
    relation: ContextRelation
    mismatched: tuple[Id, ...] = ()
    refinement: Id | None = None
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError(
                f"CompatibilityResult.id must be a RESULT-kind Id, got {self.id.kind}"
            )
        for name in ("left", "right"):
            value = getattr(self, name)
            if not isinstance(value, Id):
                raise MalformedInputError(
                    f"CompatibilityResult.{name} must be an Id, got {value!r}"
                )
            if value.kind is not IdKind.CONTEXT:
                raise MalformedInputError(
                    f"CompatibilityResult.{name} must be a CONTEXT-kind Id, "
                    f"got {value.kind}"
                )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "CompatibilityResult.activity must be an ACTIVITY-kind Id"
            )
        for name in ("left_version", "right_version"):
            value = getattr(self, name)
            if not isinstance(value, Version):
                raise MalformedInputError(
                    f"CompatibilityResult.{name} must be a Version, got {value!r}"
                )
        if not isinstance(self.relation, ContextRelation):
            raise MalformedInputError(
                f"CompatibilityResult.relation must be a ContextRelation, "
                f"got {self.relation!r}"
            )
        if not isinstance(self.mismatched, tuple) or not all(
            isinstance(k, Id) and k.kind is IdKind.ONTOLOGY_PROPERTY
            for k in self.mismatched
        ):
            raise MalformedInputError(
                "CompatibilityResult.mismatched must be a tuple of "
                "ONTOLOGY_PROPERTY-kind Id"
            )
        if len(self.mismatched) > MAX_MISMATCHED:
            raise ResourceLimitError(
                f"CompatibilityResult exceeds {MAX_MISMATCHED} mismatched keys"
            )
        if self.refinement is not None:
            if not isinstance(self.refinement, Id):
                raise MalformedInputError(
                    f"CompatibilityResult.refinement must be an Id or None, "
                    f"got {self.refinement!r}"
                )
            if self.refinement.kind is not IdKind.CONTEXT:
                raise MalformedInputError(
                    "CompatibilityResult.refinement must be a CONTEXT-kind Id"
                )
        if self.relation is ContextRelation.REFINEMENT and self.refinement is None:
            raise MalformedInputError(
                "CompatibilityResult REFINEMENT requires refinement"
            )
        if (
            self.relation is not ContextRelation.REFINEMENT
            and self.refinement is not None
        ):
            raise MalformedInputError(
                "CompatibilityResult refinement is only valid for REFINEMENT"
            )
        if (
            self.relation
            in (
                ContextRelation.COMPATIBLE,
                ContextRelation.REFINEMENT,
            )
            and self.mismatched
        ):
            raise MalformedInputError(
                "CompatibilityResult compatible/refinement outcomes cannot mismatch"
            )
        if self.relation is ContextRelation.CONTEXT_MISMATCH and not self.mismatched:
            raise MalformedInputError(
                "CompatibilityResult CONTEXT_MISMATCH requires mismatched properties"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                "CompatibilityResult.method must be a non-empty str"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"CompatibilityResult.method exceeds {MAX_METHOD_LENGTH} chars"
            )


def _result_id(
    activity: ComparisonActivity,
    left: Context,
    right: Context,
) -> Id:
    # Result identity binds the activity and both compared contexts, so two
    # distinct comparisons under the same activity never collapse to one Id.
    # A stable digest bounds the derived id (core Id.value is capped), so
    # arbitrarily long context ids cannot overflow the id limit (DoS guard).
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{left.id.kind.value}:{left.id.value}@{left.version}\x1f"
            f"{right.id.kind.value}:{right.id.value}@{right.version}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"comparison-result:{hint}:{digest}")


def compare_contexts(
    left: Context,
    right: Context,
    activity: ComparisonActivity,
) -> CompatibilityResult:
    """Compare two contexts under a distinct auditable activity.

    Deterministic over immutable inputs. Raises :class:`MalformedInputError`
    when arguments are not the required types or the activity shares a context's
    provenance reference.
    """

    if not isinstance(left, Context):
        raise MalformedInputError(
            f"compare_contexts left must be a Context, got {left!r}"
        )
    if not isinstance(right, Context):
        raise MalformedInputError(
            f"compare_contexts right must be a Context, got {right!r}"
        )
    if not isinstance(activity, ComparisonActivity):
        raise MalformedInputError(
            f"compare_contexts activity must be a ComparisonActivity, got {activity!r}"
        )
    if (
        activity.provenance == left.provenance
        or activity.provenance == right.provenance
    ):
        raise MalformedInputError(
            "comparison activity provenance must be distinct from context provenance"
        )

    def make(
        relation: ContextRelation,
        mismatched: tuple[Id, ...] = (),
        refinement: Id | None = None,
        uncertainty: Uncertainty | None = None,
    ) -> CompatibilityResult:
        return CompatibilityResult(
            id=_result_id(activity, left, right),
            left=left.id,
            left_version=left.version,
            right=right.id,
            right_version=right.version,
            relation=relation,
            mismatched=mismatched,
            refinement=refinement,
            activity=activity.id,
            method=activity.method,
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            uncertainty=uncertainty,
        )

    # A context with no applicability dimensions cannot be scoped: abstain.
    if len(left.dimensions) == 0 or len(right.dimensions) == 0:
        return make(
            ContextRelation.UNDERSPECIFIED,
            uncertainty=Uncertainty(
                "a compared context has no applicability dimensions"
            ),
        )

    left_map = {d.property_id: d for d in left.dimensions}
    right_map = {d.property_id: d for d in right.dimensions}
    ambiguous_label_ids = tuple(
        dict.fromkeys(
            property_id
            for left_dimension in left.dimensions
            for right_dimension in right.dimensions
            if left_dimension.property.label == right_dimension.property.label
            and left_dimension.property_id != right_dimension.property_id
            for property_id in (
                left_dimension.property_id,
                right_dimension.property_id,
            )
        )
    )
    if ambiguous_label_ids:
        return make(
            ContextRelation.UNDERSPECIFIED,
            ambiguous_label_ids,
            uncertainty=Uncertainty(
                "equal property labels have different ontology identities"
            ),
        )
    shared = [k for k in left_map if k in right_map]
    vocabulary_version_mismatches = [
        k
        for k in shared
        if left_map[k].property.version != right_map[k].property.version
    ]
    if vocabulary_version_mismatches:
        return make(
            ContextRelation.UNDERSPECIFIED,
            tuple(vocabulary_version_mismatches),
            uncertainty=Uncertainty(
                "shared dimensions use different ontology property versions"
            ),
        )
    mismatched = [k for k in shared if left_map[k].value != right_map[k].value]

    if mismatched:
        # CONTEXT_MISMATCH requires every differing shared axis to be
        # interpretable; if any differing axis lacks a definition on both
        # sides, abstain rather than classify (see relation docstring).
        interpretable = all(
            left_map[k].definition is not None or right_map[k].definition is not None
            for k in mismatched
        )
        if interpretable:
            return make(ContextRelation.CONTEXT_MISMATCH, tuple(mismatched))
        return make(
            ContextRelation.UNDERSPECIFIED,
            tuple(mismatched),
            uncertainty=Uncertainty(
                "differing dimensions lack definitions; cannot interpret"
            ),
        )

    left_only = [k for k in left_map if k not in right_map]
    right_only = [k for k in right_map if k not in left_map]
    if not left_only and not right_only:
        return make(ContextRelation.COMPATIBLE)
    if not left_only and right_only:
        # right adds applicability axes: right refines/narrows left
        return make(ContextRelation.REFINEMENT, refinement=right.id)
    if not right_only and left_only:
        # left adds applicability axes: left refines/narrows right
        return make(ContextRelation.REFINEMENT, refinement=left.id)
    # both add distinct axes but agree on all shared axes: ambiguous overlap
    # treated as compatible (documented baseline decision)
    return make(ContextRelation.COMPATIBLE)
