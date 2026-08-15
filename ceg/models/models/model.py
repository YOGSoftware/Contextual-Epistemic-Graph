"""Model: a first-class explanatory structure.

A model is an immutable, versioned, provenance-bearing explanatory structure
with assumptions, parameters, predictions, and a validity domain
(docs/CONTEXTUAL_EPISTEMIC_GRAPH.md: "Model/Theory: first-class explanatory
structure with assumptions, parameters, predictions, and validity domain"). It
carries a stable :class:`Id` of kind MODEL, a schema version, a provenance
reference, an optional uncertainty note, and a lifecycle status. A model is not
a truth verdict: it is valid *within* its stated validity domain, and competing
models may coexist (docs/E2E_SCENARIOS.md scenario 24).

The :class:`Approximation` component records that this model approximates a
broader model within an optional validity domain (the EXAMPLES.md
scale/approximation fixture; KNOWLEDGE_GRAPH.md `approximates` relation). The
approximation is *declared* on the model and mirrored by
:func:`assess_approximation`; the module never infers an approximation itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version

from .assumption import Assumption
from .object import ModelObject
from .prediction import Prediction
from .validity_domain import ValidityDomain

__all__ = ["Approximation", "Model", "ModelStatus"]

MAX_LABEL_LENGTH = 1_024
MAX_TEXT_LENGTH = 1_024
MAX_COMPONENTS = 1_024


class ModelStatus(Enum):
    """Lifecycle status of a model.

    A model is initially ``PROPOSED`` rather than established
    (docs/E2E_SCENARIOS.md scenario 23); ``QUARANTINED`` marks a model whose
    provenance or content is fabricated or hostile (fabricated artifacts are
    quarantined, not deleted).
    """

    PROPOSED = "proposed"
    ESTABLISHED = "established"
    DEPRECATED = "deprecated"
    QUARANTINED = "quarantined"


@dataclass(frozen=True)
class Approximation:
    """A declared approximation relationship to a broader model.

    ``broader`` and ``broader_version`` identify the exact broader-model
    revision this model approximates. ``validity`` is the optional
    :class:`ValidityDomain` under which the approximation holds.
    """

    broader: Id
    broader_version: Version
    validity: ValidityDomain | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.broader, Id):
            raise MalformedInputError(
                f"Approximation.broader must be an Id, got {self.broader!r}"
            )
        if self.broader.kind is not IdKind.MODEL:
            raise MalformedInputError(
                f"Approximation.broader must be a MODEL-kind Id, "
                f"got {self.broader.kind}"
            )
        if not isinstance(self.broader_version, Version):
            raise MalformedInputError(
                "Approximation.broader_version must be a Version, "
                f"got {self.broader_version!r}"
            )
        if self.validity is not None and not isinstance(self.validity, ValidityDomain):
            raise MalformedInputError(
                f"Approximation.validity must be a ValidityDomain or None, "
                f"got {self.validity!r}"
            )


@dataclass(frozen=True, kw_only=True)
class Model(ModelObject):
    """An explanatory structure with assumptions, predictions, and validity.

    ``assumptions``/``predictions``/``parameters`` are bounded component
    tuples; ``validity`` is the optional :class:`ValidityDomain`;
    ``approximations`` are the declared approximation relationships;
    ``status`` is the lifecycle status (default PROPOSED); ``label`` is an
    optional human-readable name.
    """

    assumptions: tuple[Assumption, ...]
    parameters: tuple[str, ...]
    predictions: tuple[Prediction, ...]
    validity: ValidityDomain | None = None
    approximations: tuple[Approximation, ...] = ()
    label: str | None = None
    status: ModelStatus = ModelStatus.PROPOSED

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.MODEL:
            raise MalformedInputError(
                f"Model.id must be a MODEL-kind Id, got {self.id.kind}"
            )
        self._validate_components()
        self._validate_texts()
        if self.validity is not None and not isinstance(self.validity, ValidityDomain):
            raise MalformedInputError(
                f"Model.validity must be a ValidityDomain or None, "
                f"got {self.validity!r}"
            )
        if not isinstance(self.status, ModelStatus):
            raise MalformedInputError(
                f"Model.status must be a ModelStatus, got {self.status!r}"
            )
        if any(
            approximation.broader == self.id for approximation in self.approximations
        ):
            raise MalformedInputError(
                "Model cannot declare that it approximates itself"
            )

    def _validate_components(self) -> None:
        if not isinstance(self.assumptions, tuple) or not all(
            isinstance(a, Assumption) for a in self.assumptions
        ):
            raise MalformedInputError("Model.assumptions must be a tuple of Assumption")
        if not isinstance(self.predictions, tuple) or not all(
            isinstance(p, Prediction) for p in self.predictions
        ):
            raise MalformedInputError("Model.predictions must be a tuple of Prediction")
        if not isinstance(self.approximations, tuple) or not all(
            isinstance(a, Approximation) for a in self.approximations
        ):
            raise MalformedInputError(
                "Model.approximations must be a tuple of Approximation"
            )
        if not isinstance(self.parameters, tuple) or not all(
            isinstance(p, str) for p in self.parameters
        ):
            raise MalformedInputError("Model.parameters must be a tuple of str")
        for name in ("assumptions", "predictions", "approximations", "parameters"):
            length = len(getattr(self, name))
            if length > MAX_COMPONENTS:
                raise ResourceLimitError(f"Model.{name} exceeds {MAX_COMPONENTS} items")

    def _validate_texts(self) -> None:
        for parameter in self.parameters:
            if not isinstance(parameter, str) or parameter == "":
                raise MalformedInputError("Model parameters must be non-empty str")
            if len(parameter) > MAX_TEXT_LENGTH:
                raise ResourceLimitError(
                    f"Model parameter exceeds {MAX_TEXT_LENGTH} chars"
                )
        if self.label is not None:
            if not isinstance(self.label, str) or self.label == "":
                raise MalformedInputError(
                    f"Model.label must be a non-empty str or None, got {self.label!r}"
                )
            if len(self.label) > MAX_LABEL_LENGTH:
                raise ResourceLimitError(
                    f"Model.label exceeds {MAX_LABEL_LENGTH} chars"
                )

    @property
    def approximates(self) -> tuple[Id, ...]:
        """The MODEL-kind ids this model declares it approximates."""
        return tuple(a.broader for a in self.approximations)

    @property
    def approximation_targets(self) -> tuple[tuple[Id, Version], ...]:
        """The exact model identity/version pairs this model approximates."""
        return tuple((a.broader, a.broader_version) for a in self.approximations)
