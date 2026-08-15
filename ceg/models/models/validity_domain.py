"""ValidityDomain: conditions where a model or claim is intended to apply.

A validity domain states the conditions under which a model or claim is
intended to apply (docs/CONTEXTUAL_EPISTEMIC_GRAPH.md: "Validity domain:
conditions where a model or claim is intended to apply"). It is a scoping
statement, never a truth verdict: a model is valid *within* a domain rather than
being simply true or false. This is the representation behind the EXAMPLES.md
`APPROXIMATES` fixture (e.g. Newtonian mechanics valid within a low-speed,
weak-field regime).

A validity domain is a component of a :class:`Model` record and of an
:class:`Approximation` declaration. ``conditions`` states the domain in text;
an optional immutable, versioned :class:`context.Context` scopes it further
without discarding context provenance or ontology vocabulary.
"""

from __future__ import annotations

from dataclasses import dataclass

from context import Context
from core import MalformedInputError, ResourceLimitError

__all__ = ["ValidityDomain"]

MAX_CONDITIONS_LENGTH = 1_024


@dataclass(frozen=True)
class ValidityDomain:
    """Conditions under which a model or claim is intended to apply.

    ``conditions`` is a non-empty, length-bounded statement of the domain.
    ``context`` is an optional complete Context record that scopes the domain.
    """

    conditions: str
    context: Context | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.conditions, str) or self.conditions == "":
            raise MalformedInputError(
                f"ValidityDomain.conditions must be a non-empty str, "
                f"got {self.conditions!r}"
            )
        if len(self.conditions) > MAX_CONDITIONS_LENGTH:
            raise ResourceLimitError(
                f"ValidityDomain.conditions exceeds {MAX_CONDITIONS_LENGTH} chars"
            )
        if self.context is not None and not isinstance(self.context, Context):
            raise MalformedInputError(
                "ValidityDomain.context must be a context.Context or None, "
                f"got {self.context!r}"
            )
