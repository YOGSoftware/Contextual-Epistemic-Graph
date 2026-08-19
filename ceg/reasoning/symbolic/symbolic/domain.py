"""Domain contracts for bounded symbolic reasoning."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from context import Context
from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version
from graph import Graph
from models import Model

from .object import SymbolicObject

MAX_LABEL_LENGTH = 256
MAX_FACTS = 4_096
MAX_RULES = 4_096
MAX_PREMISES = 128
MAX_MODELS = 128


@dataclass(frozen=True, order=True)
class Literal:
    """An uninterpreted propositional atom with explicit classical negation."""

    symbol: str
    negated: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str) or not self.symbol:
            raise MalformedInputError("Literal.symbol must be a non-empty str")
        if len(self.symbol) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"Literal.symbol exceeds {MAX_LABEL_LENGTH} chars")
        if not isinstance(self.negated, bool):
            raise MalformedInputError("Literal.negated must be bool")
        if any(
            ord(character) < 32 or ord(character) == 127 for character in self.symbol
        ):
            raise MalformedInputError(
                "Literal.symbol must not contain control characters"
            )

    def complement(self) -> Literal:
        return Literal(self.symbol, not self.negated)


@dataclass(frozen=True)
class Rule:
    """A named Horn rule; its semantics are profile-specific and explicit."""

    name: str
    premises: tuple[Literal, ...]
    conclusion: Literal

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name:
            raise MalformedInputError("Rule.name must be a non-empty str")
        if len(self.name) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"Rule.name exceeds {MAX_LABEL_LENGTH} chars")
        if not isinstance(self.premises, tuple) or not all(
            isinstance(premise, Literal) for premise in self.premises
        ):
            raise MalformedInputError("Rule.premises must be a tuple of Literal")
        if not self.premises:
            raise MalformedInputError("Rule requires at least one premise")
        if len(self.premises) > MAX_PREMISES:
            raise ResourceLimitError(f"Rule exceeds {MAX_PREMISES} premises")
        if len(set(self.premises)) != len(self.premises):
            raise MalformedInputError("Rule premises must be unique")
        if not isinstance(self.conclusion, Literal):
            raise MalformedInputError("Rule.conclusion must be a Literal")


class LogicKind(Enum):
    HORN_FORWARD = "horn_forward"


@dataclass(frozen=True, kw_only=True)
class LogicProfile(SymbolicObject):
    logic: LogicKind
    max_steps: int = MAX_RULES

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.MODEL:
            raise MalformedInputError("LogicProfile.id must be a MODEL-kind Id")
        if not isinstance(self.logic, LogicKind):
            raise MalformedInputError("LogicProfile.logic must be a LogicKind")
        if (
            isinstance(self.max_steps, bool)
            or not isinstance(self.max_steps, int)
            or not 1 <= self.max_steps <= MAX_RULES
        ):
            raise MalformedInputError(
                f"LogicProfile.max_steps must be in [1, {MAX_RULES}]"
            )


@dataclass(frozen=True, kw_only=True)
class TheoryInput(SymbolicObject):
    claim: Id
    claim_version: Version
    target: Literal
    facts: tuple[Literal, ...]
    rules: tuple[Rule, ...]
    graph: Graph
    context: Context
    models: tuple[Model, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.QUERY:
            raise MalformedInputError("TheoryInput.id must be a QUERY-kind Id")
        if not isinstance(self.claim, Id) or self.claim.kind is not IdKind.CLAIM:
            raise MalformedInputError("TheoryInput.claim must be a CLAIM-kind Id")
        if not isinstance(self.claim_version, Version):
            raise MalformedInputError("TheoryInput.claim_version must be a Version")
        if not isinstance(self.target, Literal):
            raise MalformedInputError("TheoryInput.target must be a Literal")
        if not isinstance(self.facts, tuple) or not all(
            isinstance(item, Literal) for item in self.facts
        ):
            raise MalformedInputError("TheoryInput.facts must be a tuple of Literal")
        if len(self.facts) > MAX_FACTS:
            raise ResourceLimitError(f"TheoryInput exceeds {MAX_FACTS} facts")
        if len(set(self.facts)) != len(self.facts):
            raise MalformedInputError("TheoryInput facts must be unique")
        if not isinstance(self.rules, tuple) or not all(
            isinstance(item, Rule) for item in self.rules
        ):
            raise MalformedInputError("TheoryInput.rules must be a tuple of Rule")
        if len(self.rules) > MAX_RULES:
            raise ResourceLimitError(f"TheoryInput exceeds {MAX_RULES} rules")
        if len({rule.name for rule in self.rules}) != len(self.rules):
            raise MalformedInputError("TheoryInput rule names must be unique")
        if not isinstance(self.graph, Graph):
            raise MalformedInputError("TheoryInput.graph must be a Graph")
        if not isinstance(self.context, Context):
            raise MalformedInputError("TheoryInput.context must be a Context")
        if not isinstance(self.models, tuple) or not all(
            isinstance(model, Model) for model in self.models
        ):
            raise MalformedInputError("TheoryInput.models must be a tuple of Model")
        if len(self.models) > MAX_MODELS:
            raise ResourceLimitError(f"TheoryInput exceeds {MAX_MODELS} models")
        if len({model.id for model in self.models}) != len(self.models):
            raise MalformedInputError(
                "TheoryInput models must have distinct stable IDs"
            )


@dataclass(frozen=True)
class ProofStep:
    rule: str
    premises: tuple[Literal, ...]
    conclusion: Literal

    def __post_init__(self) -> None:
        if not isinstance(self.rule, str) or not self.rule:
            raise MalformedInputError("ProofStep.rule must be non-empty")
        if len(self.rule) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"ProofStep.rule exceeds {MAX_LABEL_LENGTH}")
        if not isinstance(self.premises, tuple) or not all(
            isinstance(item, Literal) for item in self.premises
        ):
            raise MalformedInputError("ProofStep.premises must be a tuple of Literal")
        if not isinstance(self.conclusion, Literal):
            raise MalformedInputError("ProofStep.conclusion must be a Literal")


@dataclass(frozen=True, kw_only=True)
class ProofTrace(SymbolicObject):
    theory: Id
    theory_version: Version
    conclusion: Literal
    steps: tuple[ProofStep, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.PATH:
            raise MalformedInputError("ProofTrace.id must be a PATH-kind Id")
        if not isinstance(self.theory, Id) or self.theory.kind is not IdKind.QUERY:
            raise MalformedInputError("ProofTrace.theory must be a QUERY-kind Id")
        if not isinstance(self.theory_version, Version):
            raise MalformedInputError("ProofTrace.theory_version must be a Version")
        if not isinstance(self.conclusion, Literal):
            raise MalformedInputError("ProofTrace.conclusion must be a Literal")
        if not isinstance(self.steps, tuple) or not all(
            isinstance(step, ProofStep) for step in self.steps
        ):
            raise MalformedInputError("ProofTrace.steps must be a tuple of ProofStep")
        if len(self.steps) > MAX_RULES:
            raise ResourceLimitError(f"ProofTrace exceeds {MAX_RULES} steps")
        if self.steps and self.steps[-1].conclusion != self.conclusion:
            raise MalformedInputError(
                "ProofTrace final step must derive its conclusion"
            )


class EntailmentStatus(Enum):
    ENTAILED = "entailed"
    CONTRADICTED = "contradicted"
    BOTH = "both"
    UNKNOWN = "unknown"


@dataclass(frozen=True, kw_only=True)
class EntailmentResult(SymbolicObject):
    target: Id
    target_version: Version
    theory: Id
    theory_version: Version
    literal: Literal
    status: EntailmentStatus
    context: Context
    graph: Id
    graph_version: Version
    model_revisions: tuple[tuple[Id, Version], ...]
    activity: Id
    method: str
    positive_trace: ProofTrace | None = None
    negative_trace: ProofTrace | None = None
    uncertainty: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("EntailmentResult.id must be a RESULT-kind Id")
        if not isinstance(self.target, Id) or self.target.kind is not IdKind.CLAIM:
            raise MalformedInputError("EntailmentResult.target must be a CLAIM-kind Id")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError(
                "EntailmentResult.target_version must be a Version"
            )
        if not isinstance(self.theory, Id) or self.theory.kind is not IdKind.QUERY:
            raise MalformedInputError("EntailmentResult.theory must be a QUERY-kind Id")
        if not isinstance(self.theory_version, Version):
            raise MalformedInputError(
                "EntailmentResult.theory_version must be a Version"
            )
        if not isinstance(self.literal, Literal) or not isinstance(
            self.status, EntailmentStatus
        ):
            raise MalformedInputError("EntailmentResult literal/status are malformed")
        if not isinstance(self.context, Context):
            raise MalformedInputError("EntailmentResult.context must be a Context")
        if (
            not isinstance(self.graph, Id)
            or self.graph.kind is not IdKind.GRAPH
            or not isinstance(self.graph_version, Version)
        ):
            raise MalformedInputError("EntailmentResult graph revision is malformed")
        if not isinstance(self.model_revisions, tuple) or not all(
            isinstance(item, tuple)
            and len(item) == 2
            and isinstance(item[0], Id)
            and item[0].kind is IdKind.MODEL
            and isinstance(item[1], Version)
            for item in self.model_revisions
        ):
            raise MalformedInputError("EntailmentResult.model_revisions is malformed")
        if len(set(self.model_revisions)) != len(self.model_revisions):
            raise MalformedInputError("EntailmentResult model revisions must be unique")
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError("EntailmentResult.activity must be ACTIVITY-kind")
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("EntailmentResult.method must be non-empty")
        if len(self.method) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(
                f"EntailmentResult.method exceeds {MAX_LABEL_LENGTH}"
            )
        if self.status is EntailmentStatus.ENTAILED and self.positive_trace is None:
            raise MalformedInputError("ENTAILED requires a positive trace")
        if self.status is EntailmentStatus.CONTRADICTED and self.negative_trace is None:
            raise MalformedInputError("CONTRADICTED requires a negative trace")
        if self.status is EntailmentStatus.BOTH and (
            self.positive_trace is None or self.negative_trace is None
        ):
            raise MalformedInputError("BOTH requires positive and negative traces")
        if self.status is EntailmentStatus.UNKNOWN and not self.uncertainty:
            raise MalformedInputError("UNKNOWN requires uncertainty")
        if self.status is not EntailmentStatus.UNKNOWN and self.uncertainty is not None:
            raise MalformedInputError("uncertainty is reserved for UNKNOWN")
        for trace in (self.positive_trace, self.negative_trace):
            if trace is not None and not isinstance(trace, ProofTrace):
                raise MalformedInputError("EntailmentResult traces must be ProofTrace")
            if trace is not None and (
                trace.theory != self.theory
                or trace.theory_version != self.theory_version
                or trace.version != self.version
                or trace.provenance != self.provenance
                or trace.timestamp != self.timestamp
            ):
                raise MalformedInputError(
                    "EntailmentResult trace envelope is inconsistent"
                )
        if (
            self.positive_trace is not None
            and self.positive_trace.conclusion != self.literal
        ):
            raise MalformedInputError(
                "positive trace must conclude the requested literal"
            )
        if (
            self.negative_trace is not None
            and self.negative_trace.conclusion != self.literal.complement()
        ):
            raise MalformedInputError(
                "negative trace must conclude the literal complement"
            )
        if self.status is EntailmentStatus.ENTAILED and self.negative_trace is not None:
            raise MalformedInputError("ENTAILED cannot carry a negative trace")
        if (
            self.status is EntailmentStatus.CONTRADICTED
            and self.positive_trace is not None
        ):
            raise MalformedInputError("CONTRADICTED cannot carry a positive trace")
        if self.status is EntailmentStatus.UNKNOWN and (
            self.positive_trace is not None or self.negative_trace is not None
        ):
            raise MalformedInputError("UNKNOWN cannot carry a proof trace")


@dataclass(frozen=True, kw_only=True)
class SymbolicActivity(SymbolicObject):
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("SymbolicActivity.id must be ACTIVITY-kind")
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("SymbolicActivity.method must be non-empty")
        if len(self.method) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(
                f"SymbolicActivity.method exceeds {MAX_LABEL_LENGTH}"
            )
