"""CEG ontology module.

Owns shared vocabulary, schemas, mappings, and semantic constraints. Consumes
only core (stable identifiers, versions, provenance refs, typed failures); its
versioned results are consumed by graph, context, evidence, models, and
retrieval. See ceg/ontology/AGENTS.md and docs/MODULE_MAP.md.

Domain objects: Term, Class, Property, Shape, Mapping.
Behavior: SHACL-flavoured shape validation (validate_shape) with PASS/FAIL/UNKNOWN
abstention, plus vocabulary alignment mappings.
"""

from .class_ import Class, ClassStatus
from .mapping import Mapping, MappingKind, MappingStatus
from .object import OntologyObject
from .property import Property, PropertyKind, PropertyStatus
from .shape import (
    Constraint,
    ConstraintViolation,
    PropertyValues,
    Shape,
    ShapeStatus,
    ValidationActivity,
    ValidationOutcome,
    ValidationResult,
    ValidationSubject,
    ViolationCode,
    validate_shape,
)
from .term import Term, TermKind, TermStatus
from .uncertainty import Uncertainty

__all__ = [
    "Class",
    "ClassStatus",
    "Constraint",
    "ConstraintViolation",
    "Mapping",
    "MappingKind",
    "MappingStatus",
    "OntologyObject",
    "Property",
    "PropertyKind",
    "PropertyStatus",
    "PropertyValues",
    "Shape",
    "ShapeStatus",
    "Term",
    "TermKind",
    "TermStatus",
    "Uncertainty",
    "ValidationActivity",
    "ValidationOutcome",
    "ValidationResult",
    "ValidationSubject",
    "ViolationCode",
    "validate_shape",
]
