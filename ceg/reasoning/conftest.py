"""Shared deterministic fixtures for the four reasoning packages."""

from datetime import datetime, timezone

from context import Context, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from evidence import (
    Evidence,
    EvidenceActivity,
    EvidenceDirection,
    SourceLink,
    assess_dependence,
)
from graph import Graph
from models import Model
from ontology import Property

from argumentation import (
    Argument,
    ArgumentationActivity,
    ExtensionSemantics,
    SemanticsProfile,
)
from probabilistic import (
    BeliefModel,
    Distribution,
    EvidenceLikelihood,
    ProbabilityActivity,
)
from symbolic import (
    Literal,
    LogicKind,
    LogicProfile,
    SymbolicActivity,
    TheoryInput,
)

NOW = datetime(2026, 8, 15, tzinfo=timezone.utc)


def provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def context(value: str = "scope") -> Context:
    property = Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, "jurisdiction"),
        version=Version(1),
        provenance=provenance("vocabulary"),
        timestamp=NOW,
        label="jurisdiction",
    )
    return Context(
        id=Id(IdKind.CONTEXT, value),
        version=Version(1),
        provenance=provenance(f"{value}-source"),
        timestamp=NOW,
        dimensions=(Dimension(property, "test"),),
    )


def graph() -> Graph:
    return Graph(
        id=Id(IdKind.GRAPH, "reasoning-graph"),
        version=Version(1),
        provenance=provenance("graph-source"),
        timestamp=NOW,
    )


def model() -> Model:
    return Model(
        id=Id(IdKind.MODEL, "scientific-model"),
        version=Version(2),
        provenance=provenance("model-source"),
        timestamp=NOW,
        assumptions=(),
        parameters=(),
        predictions=(),
    )


def claim(value: str = "claim") -> Id:
    return Id(IdKind.CLAIM, value)


def theory(
    *,
    facts: tuple[Literal, ...],
    rules=(),
    target: Literal | None = None,
    scope: Context | None = None,
) -> TheoryInput:
    return TheoryInput(
        id=Id(IdKind.QUERY, "theory"),
        version=Version(3),
        provenance=provenance("theory-source"),
        timestamp=NOW,
        claim=claim(),
        claim_version=Version(4),
        target=target or Literal("target"),
        facts=facts,
        rules=rules,
        graph=graph(),
        context=scope or context(),
        models=(model(),),
    )


def logic_profile(max_steps: int = 100) -> LogicProfile:
    return LogicProfile(
        id=Id(IdKind.MODEL, "horn-profile"),
        version=Version(1),
        provenance=provenance("logic-profile"),
        timestamp=NOW,
        logic=LogicKind.HORN_FORWARD,
        max_steps=max_steps,
    )


def symbolic_activity() -> SymbolicActivity:
    return SymbolicActivity(
        id=Id(IdKind.ACTIVITY, "symbolic-run"),
        version=Version(5),
        provenance=provenance("symbolic-run"),
        timestamp=NOW,
        method="ceg.symbolic.horn-forward-v1",
    )


def evidence(value: str, *, source: str | None = None) -> Evidence:
    identifier = Id(IdKind.EVIDENCE, value)
    return Evidence(
        id=identifier,
        version=Version(1),
        provenance=provenance(f"{value}-source"),
        timestamp=NOW,
        observation=Id(IdKind.OBSERVATION, f"observation-{value}"),
        observation_version=Version(1),
        claim=claim(),
        link=SourceLink(identifier, Id(IdKind.SOURCE, source or f"source-{value}")),
        direction=EvidenceDirection.SUPPORT,
        label=value,
    )


def dependence(items: tuple[Evidence, ...]):
    activity = EvidenceActivity(
        id=Id(IdKind.ACTIVITY, "dependence-run"),
        version=Version(1),
        provenance=provenance("dependence-run"),
        timestamp=NOW,
        method="ceg.evidence.dependence",
    )
    return assess_dependence(items, activity)


def belief(scope: Context | None = None) -> BeliefModel:
    return BeliefModel(
        id=Id(IdKind.MODEL, "belief-model"),
        version=Version(1),
        provenance=provenance("belief-source"),
        timestamp=NOW,
        target=claim(),
        target_version=Version(4),
        context=scope or context(),
        model=model(),
        prior=Distribution(("true", "false"), (0.5, 0.5)),
    )


def likelihood(item: Evidence, if_true: float = 0.8, if_false: float = 0.2):
    return EvidenceLikelihood(evidence=item, if_true=if_true, if_false=if_false)


def probability_activity() -> ProbabilityActivity:
    return ProbabilityActivity(
        id=Id(IdKind.ACTIVITY, "probability-run"),
        version=Version(2),
        provenance=provenance("probability-run"),
        timestamp=NOW,
        method="ceg.probabilistic.binary-bayes-v1",
    )


def argument(value: str, *, scope: Context | None = None) -> Argument:
    return Argument(
        id=Id(IdKind.ARGUMENT, value),
        version=Version(1),
        provenance=provenance(f"argument-{value}"),
        timestamp=NOW,
        conclusion=claim(),
        conclusion_version=Version(4),
        premises=((Id(IdKind.EVIDENCE, f"premise-{value}"), Version(1)),),
        context=scope or context(),
    )


def semantics_profile() -> SemanticsProfile:
    return SemanticsProfile(
        id=Id(IdKind.MODEL, "grounded-profile"),
        version=Version(1),
        provenance=provenance("argument-profile"),
        timestamp=NOW,
        semantics=ExtensionSemantics.GROUNDED,
    )


def argument_activity() -> ArgumentationActivity:
    return ArgumentationActivity(
        id=Id(IdKind.ACTIVITY, "argument-run"),
        version=Version(2),
        provenance=provenance("argument-run"),
        timestamp=NOW,
        method="ceg.argumentation.grounded-v1",
    )
