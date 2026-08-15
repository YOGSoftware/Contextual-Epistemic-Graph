"""Shape: a SHACL-aligned semantic constraint, and validation against it.

A :class:`Shape` is a vocabulary record carrying :class:`Constraint` objects
that express property cardinality and datatype constraints (SHACL-flavoured
[W3C-SHACL-2017]). Validation against a set of property values yields a
:class:`ValidationResult` with an outcome:

- ``PASS`` — every constraint is satisfied;
- ``FAIL`` — at least one constraint is violated (a typed result, not an error);
- ``UNKNOWN`` — the shape is underspecified (no constraints), so the module
  abstains rather than guessing a verdict ("unknown is valid").

Constraint validation is deterministic over the supplied values. An
underspecified constraint (none of min_count/max_count/datatype set) is
malformed input, rejected at construction.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum

from core import Id, IdKind, MalformedInputError, UnsupportedSemanticsError

from .object import OntologyObject
from .uncertainty import Uncertainty

__all__ = [
    "Constraint",
    "Shape",
    "ShapeStatus",
    "ValidationOutcome",
    "ValidationResult",
    "validate_shape",
]

# Supported datatype labels for constraint validation.
SUPPORTED_DATATYPES = frozenset({"string", "integer", "decimal", "boolean"})


class ShapeStatus(Enum):
    PROPOSED = "proposed"
    STABLE = "stable"
    DEPRECATED = "deprecated"
    QUARANTINED = "quarantined"


class ValidationOutcome(Enum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Constraint:
    """A single property constraint on a shape.

    At least one of ``min_count``/``max_count``/``datatype`` must be set; a
    constraint with none is underspecified and is rejected as malformed input.
    """

    property: Id
    min_count: int | None = None
    max_count: int | None = None
    datatype: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.property, Id):
            raise MalformedInputError(
                f"Constraint.property must be an Id, got {self.property!r}"
            )
        for name, value in (
            ("min_count", self.min_count),
            ("max_count", self.max_count),
        ):
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value < 0
            ):
                raise MalformedInputError(
                    f"Constraint.{name} must be a non-negative int or None, "
                    f"got {value!r}"
                )
        if self.datatype is not None:
            if not isinstance(self.datatype, str) or self.datatype == "":
                raise MalformedInputError(
                    f"Constraint.datatype must be a non-empty str or None, "
                    f"got {self.datatype!r}"
                )
            if self.datatype not in SUPPORTED_DATATYPES:
                raise UnsupportedSemanticsError(
                    f"unsupported constraint datatype {self.datatype!r}"
                )
        if self.min_count is None and self.max_count is None and self.datatype is None:
            raise MalformedInputError(
                "Constraint is underspecified: set at least one of "
                "min_count/max_count/datatype"
            )
        if (
            self.min_count is not None
            and self.max_count is not None
            and self.min_count > self.max_count
        ):
            raise MalformedInputError(
                "Constraint.min_count must not exceed Constraint.max_count"
            )


@dataclass(frozen=True, kw_only=True)
class Shape(OntologyObject):
    label: str
    definition: str | None = None
    constraints: tuple[Constraint, ...] = ()
    status: ShapeStatus = ShapeStatus.PROPOSED

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Shape.label must be a non-empty str, got {self.label!r}"
            )
        if self.definition is not None and not isinstance(self.definition, str):
            raise MalformedInputError(
                f"Shape.definition must be str or None, got {self.definition!r}"
            )
        if not isinstance(self.constraints, tuple) or not all(
            isinstance(c, Constraint) for c in self.constraints
        ):
            raise MalformedInputError(
                f"Shape.constraints must be a tuple of Constraint, "
                f"got {self.constraints!r}"
            )
        if not isinstance(self.status, ShapeStatus):
            raise MalformedInputError(
                f"Shape.status must be a ShapeStatus, got {self.status!r}"
            )


@dataclass(frozen=True, kw_only=True)
class ValidationResult(OntologyObject):
    """The versioned result of validating a shape against property values."""

    shape: Id
    outcome: ValidationOutcome
    violations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isinstance(self.shape, Id):
            raise MalformedInputError(
                f"ValidationResult.shape must be an Id, got {self.shape!r}"
            )
        if not isinstance(self.outcome, ValidationOutcome):
            raise MalformedInputError(
                f"ValidationResult.outcome must be a ValidationOutcome, "
                f"got {self.outcome!r}"
            )
        if not isinstance(self.violations, tuple) or not all(
            isinstance(v, str) for v in self.violations
        ):
            raise MalformedInputError(
                f"ValidationResult.violations must be a tuple of str, "
                f"got {self.violations!r}"
            )

    @property
    def passed(self) -> bool:
        return self.outcome is ValidationOutcome.PASS


def _matches(datatype: str, value: object) -> bool:
    if datatype == "string":
        return isinstance(value, str)
    if datatype == "integer":
        # bool is an int subclass; reject as adversarial.
        return isinstance(value, int) and not isinstance(value, bool)
    if datatype == "decimal":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if datatype == "boolean":
        return isinstance(value, bool)
    raise UnsupportedSemanticsError(f"unsupported datatype {datatype!r}")


def validate_shape(
    shape: Shape, values: Mapping[str, tuple[object, ...]]
) -> ValidationResult:
    """Validate ``shape`` against property ``values``.

    Deterministic over the inputs. Returns a versioned :class:`ValidationResult`
    whose provenance anchors to the shape's provenance record (no provenance
    module exists to mint a fresh event) and whose id is derived deterministically
    from the shape id and outcome (idempotent: identical inputs yield identical
    result identity).
    """
    if not isinstance(shape, Shape):
        raise MalformedInputError(
            f"validate_shape shape must be a Shape, got {shape!r}"
        )
    if not isinstance(values, Mapping):
        raise MalformedInputError(
            f"validate_shape values must be a Mapping, got {values!r}"
        )
    for key, supplied_values in values.items():
        if not isinstance(key, str) or key == "":
            raise MalformedInputError(
                f"validate_shape property keys must be non-empty str, got {key!r}"
            )
        if not isinstance(supplied_values, tuple):
            raise MalformedInputError(
                "validate_shape property values must be tuples, "
                f"got {supplied_values!r} for {key!r}"
            )

    if len(shape.constraints) == 0:
        # Underspecified shape: abstain, do not guess.
        return ValidationResult(
            id=Id(IdKind.ENTITY, f"{shape.id.value}#validate:unknown"),
            shape=shape.id,
            outcome=ValidationOutcome.UNKNOWN,
            version=shape.version,
            provenance=shape.provenance,
            timestamp=shape.timestamp,
            uncertainty=Uncertainty(
                f"shape {shape.id} has no constraints; outcome unknown"
            ),
        )

    violations: list[str] = []
    for c in shape.constraints:
        prop_name = c.property.value
        vals = values.get(prop_name, ())
        if c.min_count is not None and len(vals) < c.min_count:
            violations.append(
                f"{prop_name}: expected at least {c.min_count}, got {len(vals)}"
            )
        if c.max_count is not None and len(vals) > c.max_count:
            violations.append(
                f"{prop_name}: expected at most {c.max_count}, got {len(vals)}"
            )
        if c.datatype is not None:
            for v in vals:
                if not _matches(c.datatype, v):
                    violations.append(
                        f"{prop_name}: value {v!r} does not match datatype {c.datatype}"
                    )

    outcome = ValidationOutcome.FAIL if violations else ValidationOutcome.PASS
    return ValidationResult(
        id=Id(IdKind.ENTITY, f"{shape.id.value}#validate:{outcome.value}"),
        shape=shape.id,
        outcome=outcome,
        violations=tuple(violations),
        version=shape.version,
        provenance=shape.provenance,
        timestamp=shape.timestamp,
    )
