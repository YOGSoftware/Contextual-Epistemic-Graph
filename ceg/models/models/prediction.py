"""Prediction: a statement a model makes about an outcome.

A prediction is a proposition a model derives about a target claim, scoped by
an optional context and carrying an optional calibrated probability. A
probability is a belief under the model, never equated with truth (models
invariant: never equate confidence with truth). Predictions are components of a
:class:`Model` record; discriminating predictions are compared downstream by
the `reasoning` module (docs/E2E_SCENARIOS.md scenario 24).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError

__all__ = ["Prediction"]

MAX_TEXT_LENGTH = 1_024


@dataclass(frozen=True)
class Prediction:
    """A proposition a model predicts.

    ``text`` is the non-empty, length-bounded predicted statement. ``target``
    is the optional claim Id the prediction bears on. ``context`` is the
    optional CONTEXT-kind Id under which the prediction is scoped.
    ``probability`` is an optional belief in [0, 1], not a truth claim.
    """

    text: str
    target: Id | None = None
    context: Id | None = None
    probability: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or self.text == "":
            raise MalformedInputError(
                f"Prediction.text must be a non-empty str, got {self.text!r}"
            )
        if len(self.text) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(
                f"Prediction.text exceeds {MAX_TEXT_LENGTH} chars"
            )
        if self.target is not None:
            if not isinstance(self.target, Id):
                raise MalformedInputError(
                    f"Prediction.target must be an Id or None, got {self.target!r}"
                )
            if self.target.kind is not IdKind.CLAIM:
                raise MalformedInputError(
                    f"Prediction.target must be a CLAIM-kind Id, got {self.target.kind}"
                )
        if self.context is not None:
            if not isinstance(self.context, Id):
                raise MalformedInputError(
                    f"Prediction.context must be an Id or None, got {self.context!r}"
                )
            if self.context.kind is not IdKind.CONTEXT:
                raise MalformedInputError(
                    f"Prediction.context must be a CONTEXT-kind Id, "
                    f"got {self.context.kind}"
                )
        if self.probability is not None:
            if not isinstance(self.probability, float):
                raise MalformedInputError(
                    f"Prediction.probability must be a float or None, "
                    f"got {self.probability!r}"
                )
            if not math.isfinite(self.probability):
                raise MalformedInputError(
                    "Prediction.probability must be finite"
                )
            if not 0.0 <= self.probability <= 1.0:
                raise MalformedInputError(
                    f"Prediction.probability must be in [0, 1], "
                    f"got {self.probability}"
                )
