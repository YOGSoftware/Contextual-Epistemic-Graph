"""SHACL-flavoured shapes and auditable validation contracts.

Validation is deterministic over immutable, identified inputs. A subject owns
canonical property IDs and an explicit exact context revision; a separate
activity owns the validation method/version, provenance, and time. Results
preserve both identities and return structured violations.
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
    UnsupportedSemanticsError,
    Version,
)

from .object import OntologyObject
from .uncertainty import Uncertainty

__all__ = [
    "Constraint",
    "ConstraintViolation",
    "PropertyValues",
    "Shape",
    "ShapeStatus",
    "ValidationActivity",
    "ValidationOutcome",
    "ValidationResult",
    "ValidationSubject",
    "ViolationCode",
    "validate_shape",
]

SUPPORTED_DATATYPES = frozenset({"string", "integer", "decimal", "boolean"})
MAX_PROPERTIES = 1_024
MAX_VALUES_PER_PROPERTY = 10_000
MAX_CONSTRAINTS = 10_000
MAX_VIOLATIONS = 10_000
MAX_METHOD_LENGTH = 256
MAX_MESSAGE_LENGTH = 1_024
MAX_TEXT_LENGTH = 1_024


class ShapeStatus(Enum):
    PROPOSED = "proposed"
    STABLE = "stable"
    DEPRECATED = "deprecated"
    QUARANTINED = "quarantined"


class ValidationOutcome(Enum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


class ViolationCode(Enum):
    MIN_COUNT = "min_count"
    MAX_COUNT = "max_count"
    DATATYPE = "datatype"


@dataclass(frozen=True)
class Constraint:
    property: Id
    min_count: int | None = None
    max_count: int | None = None
    datatype: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.property, Id):
            raise MalformedInputError(
                f"Constraint.property must be an Id, got {self.property!r}"
            )
        if self.property.kind is not IdKind.ONTOLOGY_PROPERTY:
            raise MalformedInputError(
                "Constraint.property must be an ONTOLOGY_PROPERTY-kind Id"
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
        if self.id.kind is not IdKind.ONTOLOGY_SHAPE:
            raise MalformedInputError("Shape.id must be an ONTOLOGY_SHAPE-kind Id")
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Shape.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(f"Shape.label exceeds {MAX_TEXT_LENGTH} chars")
        if self.definition is not None and not isinstance(self.definition, str):
            raise MalformedInputError(
                f"Shape.definition must be str or None, got {self.definition!r}"
            )
        if self.definition is not None and len(self.definition) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(
                f"Shape.definition exceeds {MAX_TEXT_LENGTH} chars"
            )
        if not isinstance(self.constraints, tuple) or not all(
            isinstance(c, Constraint) for c in self.constraints
        ):
            raise MalformedInputError(
                f"Shape.constraints must be a tuple of Constraint, "
                f"got {self.constraints!r}"
            )
        if len(self.constraints) > MAX_CONSTRAINTS:
            raise ResourceLimitError(f"Shape exceeds {MAX_CONSTRAINTS} constraints")
        if not isinstance(self.status, ShapeStatus):
            raise MalformedInputError(
                f"Shape.status must be a ShapeStatus, got {self.status!r}"
            )


@dataclass(frozen=True)
class PropertyValues:
    """Values for one canonical property identity."""

    property: Id
    values: tuple[object, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.property, Id):
            raise MalformedInputError(
                f"PropertyValues.property must be an Id, got {self.property!r}"
            )
        if self.property.kind is not IdKind.ONTOLOGY_PROPERTY:
            raise MalformedInputError(
                "PropertyValues.property must be an ONTOLOGY_PROPERTY-kind Id"
            )
        if not isinstance(self.values, tuple):
            raise MalformedInputError(
                f"PropertyValues.values must be a tuple, got {self.values!r}"
            )
        if len(self.values) > MAX_VALUES_PER_PROPERTY:
            raise ResourceLimitError(
                f"PropertyValues exceeds {MAX_VALUES_PER_PROPERTY} values"
            )


@dataclass(frozen=True, kw_only=True)
class ValidationSubject(OntologyObject):
    """An immutable, versioned data subject supplied to shape validation."""

    context: Id | None
    context_version: Version | None = None
    properties: tuple[PropertyValues, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ENTITY:
            raise MalformedInputError("ValidationSubject.id must be an ENTITY-kind Id")
        if self.context is not None and (
            not isinstance(self.context, Id) or self.context.kind is not IdKind.CONTEXT
        ):
            raise MalformedInputError(
                "ValidationSubject.context must be a CONTEXT-kind Id or None"
            )
        if self.context is None and self.context_version is not None:
            raise MalformedInputError(
                "ValidationSubject.context_version requires a context"
            )
        if self.context is not None and not isinstance(self.context_version, Version):
            raise MalformedInputError(
                "ValidationSubject.context_version must be a Version when context is set"
            )
        if not isinstance(self.properties, tuple) or not all(
            isinstance(item, PropertyValues) for item in self.properties
        ):
            raise MalformedInputError(
                "ValidationSubject.properties must be a tuple of PropertyValues"
            )
        if len(self.properties) > MAX_PROPERTIES:
            raise ResourceLimitError(
                f"ValidationSubject exceeds {MAX_PROPERTIES} properties"
            )
        identities = tuple(item.property for item in self.properties)
        if len(set(identities)) != len(identities):
            raise MalformedInputError(
                "ValidationSubject contains duplicate canonical property IDs"
            )

    def values_for(self, property_id: Id) -> tuple[object, ...]:
        for item in self.properties:
            if item.property == property_id:
                return item.values
        return ()


@dataclass(frozen=True, kw_only=True)
class ValidationActivity(OntologyObject):
    """The distinct activity that performs one validation assessment."""

    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                "ValidationActivity.id must be an ACTIVITY-kind Id"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                f"ValidationActivity.method must be a non-empty str, got {self.method!r}"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"ValidationActivity.method exceeds {MAX_METHOD_LENGTH} chars"
            )


@dataclass(frozen=True)
class ConstraintViolation:
    """A machine-readable violation; message is presentation-only detail."""

    property: Id
    constraint_index: int
    code: ViolationCode
    message: str

    def __post_init__(self) -> None:
        if not isinstance(self.property, Id):
            raise MalformedInputError(
                f"ConstraintViolation.property must be an Id, got {self.property!r}"
            )
        if self.property.kind is not IdKind.ONTOLOGY_PROPERTY:
            raise MalformedInputError(
                "ConstraintViolation.property must be an ONTOLOGY_PROPERTY-kind Id"
            )
        if (
            isinstance(self.constraint_index, bool)
            or not isinstance(self.constraint_index, int)
            or self.constraint_index < 0
        ):
            raise MalformedInputError(
                "ConstraintViolation.constraint_index must be a non-negative int"
            )
        if not isinstance(self.code, ViolationCode):
            raise MalformedInputError(
                f"ConstraintViolation.code must be a ViolationCode, got {self.code!r}"
            )
        if not isinstance(self.message, str) or self.message == "":
            raise MalformedInputError(
                "ConstraintViolation.message must be a non-empty str"
            )
        if len(self.message) > MAX_MESSAGE_LENGTH:
            raise ResourceLimitError(
                f"ConstraintViolation.message exceeds {MAX_MESSAGE_LENGTH} chars"
            )


@dataclass(frozen=True, kw_only=True)
class ValidationResult(OntologyObject):
    shape: Id
    shape_version: Version
    subject: Id
    subject_version: Version
    context: Id | None
    context_version: Version | None
    activity: Id
    method: str
    outcome: ValidationOutcome
    violations: tuple[ConstraintViolation, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("ValidationResult.id must be a RESULT-kind Id")
        for name, value, expected in (
            ("shape", self.shape, IdKind.ONTOLOGY_SHAPE),
            ("subject", self.subject, IdKind.ENTITY),
            ("activity", self.activity, IdKind.ACTIVITY),
        ):
            if not isinstance(value, Id) or value.kind is not expected:
                raise MalformedInputError(
                    f"ValidationResult.{name} must be a {expected.name}-kind Id"
                )
        for name in ("shape_version", "subject_version"):
            if not isinstance(getattr(self, name), Version):
                raise MalformedInputError(f"ValidationResult.{name} must be a Version")
        if self.context is not None and (
            not isinstance(self.context, Id) or self.context.kind is not IdKind.CONTEXT
        ):
            raise MalformedInputError(
                "ValidationResult.context must be a CONTEXT-kind Id or None"
            )
        if self.context is None and self.context_version is not None:
            raise MalformedInputError(
                "ValidationResult.context_version requires a context"
            )
        if self.context is not None and not isinstance(self.context_version, Version):
            raise MalformedInputError(
                "ValidationResult.context_version must be a Version when context is set"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError("ValidationResult.method must be a non-empty str")
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"ValidationResult.method exceeds {MAX_METHOD_LENGTH} chars"
            )
        if not isinstance(self.outcome, ValidationOutcome):
            raise MalformedInputError(
                "ValidationResult.outcome must be a ValidationOutcome"
            )
        if not isinstance(self.violations, tuple) or not all(
            isinstance(item, ConstraintViolation) for item in self.violations
        ):
            raise MalformedInputError(
                "ValidationResult.violations must be a tuple of ConstraintViolation"
            )
        if len(self.violations) > MAX_VIOLATIONS:
            raise ResourceLimitError(
                f"ValidationResult exceeds {MAX_VIOLATIONS} violations"
            )
        if self.outcome is ValidationOutcome.FAIL and not self.violations:
            raise MalformedInputError(
                "ValidationResult FAIL outcome requires violations"
            )
        if self.outcome is not ValidationOutcome.FAIL and self.violations:
            raise MalformedInputError(
                "ValidationResult violations require a FAIL outcome"
            )

    @property
    def passed(self) -> bool:
        return self.outcome is ValidationOutcome.PASS


def _matches(datatype: str, value: object) -> bool:
    if datatype == "string":
        return isinstance(value, str)
    if datatype == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if datatype == "decimal":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if datatype == "boolean":
        return isinstance(value, bool)
    raise UnsupportedSemanticsError(f"unsupported datatype {datatype!r}")


def _result_id(
    activity: ValidationActivity,
    shape: Shape,
    subject: ValidationSubject,
) -> Id:
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{shape.id.kind.value}:{shape.id.value}@{shape.version}\x1f"
            f"{subject.id.kind.value}:{subject.id.value}@{subject.version}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"validation-result:{hint}:{digest}")


def validate_shape(
    shape: Shape,
    subject: ValidationSubject,
    activity: ValidationActivity,
) -> ValidationResult:
    """Validate an identified subject under a distinct auditable activity."""

    if not isinstance(shape, Shape):
        raise MalformedInputError(
            f"validate_shape shape must be a Shape, got {shape!r}"
        )
    if not isinstance(subject, ValidationSubject):
        raise MalformedInputError(
            f"validate_shape subject must be a ValidationSubject, got {subject!r}"
        )
    if not isinstance(activity, ValidationActivity):
        raise MalformedInputError(
            f"validate_shape activity must be a ValidationActivity, got {activity!r}"
        )
    if activity.provenance in (shape.provenance, subject.provenance):
        raise MalformedInputError(
            "validation activity provenance must be distinct from input provenance"
        )

    def make_result(
        outcome: ValidationOutcome,
        violations: tuple[ConstraintViolation, ...] = (),
        uncertainty: Uncertainty | None = None,
    ) -> ValidationResult:
        return ValidationResult(
            id=_result_id(activity, shape, subject),
            shape=shape.id,
            shape_version=shape.version,
            subject=subject.id,
            subject_version=subject.version,
            context=subject.context,
            context_version=subject.context_version,
            activity=activity.id,
            method=activity.method,
            outcome=outcome,
            violations=violations,
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            uncertainty=uncertainty,
        )

    if len(shape.constraints) == 0:
        return make_result(
            ValidationOutcome.UNKNOWN,
            uncertainty=Uncertainty(
                f"shape {shape.id} has no constraints; outcome unknown"
            ),
        )

    violations: list[ConstraintViolation] = []

    def add_violation(violation: ConstraintViolation) -> None:
        if len(violations) >= MAX_VIOLATIONS:
            raise ResourceLimitError(f"validation exceeds {MAX_VIOLATIONS} violations")
        violations.append(violation)

    for index, constraint in enumerate(shape.constraints):
        values = subject.values_for(constraint.property)
        if constraint.min_count is not None and len(values) < constraint.min_count:
            add_violation(
                ConstraintViolation(
                    property=constraint.property,
                    constraint_index=index,
                    code=ViolationCode.MIN_COUNT,
                    message=(
                        f"expected at least {constraint.min_count}, got {len(values)}"
                    ),
                )
            )
        if constraint.max_count is not None and len(values) > constraint.max_count:
            add_violation(
                ConstraintViolation(
                    property=constraint.property,
                    constraint_index=index,
                    code=ViolationCode.MAX_COUNT,
                    message=(
                        f"expected at most {constraint.max_count}, got {len(values)}"
                    ),
                )
            )
        if constraint.datatype is not None:
            for value in values:
                if not _matches(constraint.datatype, value):
                    add_violation(
                        ConstraintViolation(
                            property=constraint.property,
                            constraint_index=index,
                            code=ViolationCode.DATATYPE,
                            message=(
                                f"value {value!r} does not match datatype "
                                f"{constraint.datatype}"
                            ),
                        )
                    )

    outcome = ValidationOutcome.FAIL if violations else ValidationOutcome.PASS
    return make_result(outcome, tuple(violations))
