"""Immutable structured-argument and extension contracts."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from context import Context
from core import (
    Acceptability,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from .object import ArgumentationObject

MAX_PREMISES = 1_024
MAX_ARGUMENTS = 4_096
MAX_RELATIONS = 16_384
MAX_METHOD_LENGTH = 256

Revision = tuple[Id, Version]


def _revision(value: object, owner: str, kinds: tuple[IdKind, ...]) -> None:
    if (
        not isinstance(value, tuple)
        or len(value) != 2
        or not isinstance(value[0], Id)
        or value[0].kind not in kinds
        or not isinstance(value[1], Version)
    ):
        raise MalformedInputError(f"{owner} is not a valid exact revision")


@dataclass(frozen=True, kw_only=True)
class Argument(ArgumentationObject):
    conclusion: Id
    conclusion_version: Version
    premises: tuple[Revision, ...]
    context: Context

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ARGUMENT:
            raise MalformedInputError("Argument.id must be ARGUMENT-kind")
        if (
            not isinstance(self.conclusion, Id)
            or self.conclusion.kind is not IdKind.CLAIM
        ):
            raise MalformedInputError("Argument.conclusion must be CLAIM-kind")
        if not isinstance(self.conclusion_version, Version):
            raise MalformedInputError("Argument.conclusion_version must be Version")
        if not isinstance(self.premises, tuple):
            raise MalformedInputError("Argument.premises must be a tuple")
        if len(self.premises) > MAX_PREMISES:
            raise ResourceLimitError(f"Argument exceeds {MAX_PREMISES} premises")
        for premise in self.premises:
            _revision(premise, "Argument premise", (IdKind.CLAIM, IdKind.EVIDENCE))
        if len(set(self.premises)) != len(self.premises):
            raise MalformedInputError("Argument premises must be unique")
        if not isinstance(self.context, Context):
            raise MalformedInputError("Argument.context must be a Context")


@dataclass(frozen=True, kw_only=True)
class Attack(ArgumentationObject):
    attacker: Revision
    target: Revision

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.EDGE:
            raise MalformedInputError("Attack.id must be EDGE-kind")
        _revision(self.attacker, "Attack.attacker", (IdKind.ARGUMENT,))
        _revision(self.target, "Attack.target", (IdKind.ARGUMENT,))
        if self.attacker == self.target:
            return  # Self-attacks are valid Dung structures and remain undecided.


@dataclass(frozen=True, kw_only=True)
class Support(ArgumentationObject):
    supporter: Revision
    target: Revision

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.EDGE:
            raise MalformedInputError("Support.id must be EDGE-kind")
        _revision(self.supporter, "Support.supporter", (IdKind.ARGUMENT,))
        _revision(self.target, "Support.target", (IdKind.ARGUMENT,))


class ExtensionSemantics(Enum):
    GROUNDED = "grounded"


class SupportTreatment(Enum):
    ANNOTATIVE = "annotative"


@dataclass(frozen=True, kw_only=True)
class SemanticsProfile(ArgumentationObject):
    semantics: ExtensionSemantics
    support_treatment: SupportTreatment = SupportTreatment.ANNOTATIVE

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.MODEL:
            raise MalformedInputError("SemanticsProfile.id must be MODEL-kind")
        if not isinstance(self.semantics, ExtensionSemantics):
            raise MalformedInputError("SemanticsProfile.semantics is malformed")
        if not isinstance(self.support_treatment, SupportTreatment):
            raise MalformedInputError("SemanticsProfile.support_treatment is malformed")


@dataclass(frozen=True, kw_only=True)
class ArgumentationActivity(ArgumentationObject):
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("ArgumentationActivity.id must be ACTIVITY-kind")
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("ArgumentationActivity.method must be non-empty")
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(f"method exceeds {MAX_METHOD_LENGTH} chars")


@dataclass(frozen=True)
class ArgumentEvaluation:
    argument: Id
    version: Version
    acceptability: Acceptability

    def __post_init__(self) -> None:
        if (
            not isinstance(self.argument, Id)
            or self.argument.kind is not IdKind.ARGUMENT
        ):
            raise MalformedInputError(
                "ArgumentEvaluation.argument must be ARGUMENT-kind"
            )
        if not isinstance(self.version, Version):
            raise MalformedInputError("ArgumentEvaluation.version must be Version")
        if not isinstance(self.acceptability, Acceptability):
            raise MalformedInputError("ArgumentEvaluation.acceptability is malformed")


@dataclass(frozen=True, kw_only=True)
class Extension(ArgumentationObject):
    target: Id
    target_version: Version
    context: Context
    arguments: tuple[Revision, ...]
    attacks: tuple[Revision, ...]
    supports: tuple[Revision, ...]
    evaluations: tuple[ArgumentEvaluation, ...]
    accepted: tuple[Revision, ...]
    rejected: tuple[Revision, ...]
    undecided: tuple[Revision, ...]
    profile: Revision
    activity: Id
    method: str
    uncertainty: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("Extension.id must be RESULT-kind")
        if not isinstance(self.target, Id) or self.target.kind is not IdKind.CLAIM:
            raise MalformedInputError("Extension.target must be CLAIM-kind")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError("Extension.target_version must be Version")
        if not isinstance(self.context, Context):
            raise MalformedInputError("Extension.context must be Context")
        for name, values, kinds in (
            ("arguments", self.arguments, (IdKind.ARGUMENT,)),
            ("attacks", self.attacks, (IdKind.EDGE,)),
            ("supports", self.supports, (IdKind.EDGE,)),
            ("accepted", self.accepted, (IdKind.ARGUMENT,)),
            ("rejected", self.rejected, (IdKind.ARGUMENT,)),
            ("undecided", self.undecided, (IdKind.ARGUMENT,)),
        ):
            if not isinstance(values, tuple):
                raise MalformedInputError(f"Extension.{name} must be a tuple")
            for value in values:
                _revision(value, f"Extension.{name}", kinds)
        if len(self.arguments) > MAX_ARGUMENTS:
            raise ResourceLimitError(f"Extension exceeds {MAX_ARGUMENTS} arguments")
        if len(self.attacks) + len(self.supports) > MAX_RELATIONS:
            raise ResourceLimitError(f"Extension exceeds {MAX_RELATIONS} relations")
        if not isinstance(self.evaluations, tuple) or not all(
            isinstance(item, ArgumentEvaluation) for item in self.evaluations
        ):
            raise MalformedInputError("Extension.evaluations is malformed")
        all_states = (*self.accepted, *self.rejected, *self.undecided)
        if len(set(all_states)) != len(all_states) or set(all_states) != set(
            self.arguments
        ):
            raise MalformedInputError("Extension states must partition arguments")
        if {(item.argument, item.version) for item in self.evaluations} != set(
            self.arguments
        ):
            raise MalformedInputError("Extension evaluations must cover arguments")
        expected_states = {
            **{item: Acceptability.ACCEPTABLE for item in self.accepted},
            **{item: Acceptability.REJECTED for item in self.rejected},
            **{item: Acceptability.UNDECIDED for item in self.undecided},
        }
        if any(
            evaluation.acceptability
            is not expected_states[(evaluation.argument, evaluation.version)]
            for evaluation in self.evaluations
        ):
            raise MalformedInputError(
                "Extension evaluations must match state partitions"
            )
        _revision(self.profile, "Extension.profile", (IdKind.MODEL,))
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError("Extension.activity must be ACTIVITY-kind")
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("Extension.method must be non-empty")
