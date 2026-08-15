"""Theory: a model that explains several claims from explicit principles.

A theory is a first-class model: it carries assumptions, parameters,
predictions, and a validity domain, and adds ``principles`` — the explanatory
principles from which it derives its claims (docs/E2E_SCENARIOS.md scenario 26,
"Theory Compression": a theory explains independent empirical rules via a few
principles). A theory uses a MODEL-kind Id: a theory *is* a model.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import MalformedInputError, ResourceLimitError

from .model import Model

__all__ = ["Theory"]

MAX_TEXT_LENGTH = 1_024
MAX_PRINCIPLES = 1_024


@dataclass(frozen=True, kw_only=True)
class Theory(Model):
    """A model whose claims follow from explicit explanatory principles."""

    principles: tuple[str, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isinstance(self.principles, tuple) or not all(
            isinstance(p, str) for p in self.principles
        ):
            raise MalformedInputError(
                "Theory.principles must be a tuple of non-empty str"
            )
        for principle in self.principles:
            if principle == "":
                raise MalformedInputError(
                    "Theory.principles must be non-empty str"
                )
            if len(principle) > MAX_TEXT_LENGTH:
                raise ResourceLimitError(
                    f"Theory principle exceeds {MAX_TEXT_LENGTH} chars"
                )
        if len(self.principles) > MAX_PRINCIPLES:
            raise ResourceLimitError(
                f"Theory has more than {MAX_PRINCIPLES} principles"
            )
