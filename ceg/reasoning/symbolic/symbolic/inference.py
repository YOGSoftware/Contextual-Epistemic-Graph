"""Deterministic bounded Horn forward-chaining baseline."""

from __future__ import annotations

import hashlib

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .domain import (
    EntailmentResult,
    EntailmentStatus,
    Literal,
    LogicKind,
    LogicProfile,
    ProofStep,
    ProofTrace,
    SymbolicActivity,
    TheoryInput,
)


def _derived_id(kind: IdKind, prefix: str, *parts: object) -> Id:
    digest = hashlib.sha256("\x1f".join(map(str, parts)).encode()).hexdigest()
    return Id(kind, f"{prefix}:{digest}")


def _trace(
    theory: TheoryInput,
    activity: SymbolicActivity,
    conclusion: Literal,
    derivations: dict[Literal, ProofStep],
) -> ProofTrace:
    ordered: list[ProofStep] = []
    visited: set[Literal] = set()

    def visit(literal: Literal) -> None:
        if literal in visited:
            return
        visited.add(literal)
        step = derivations.get(literal)
        if step is None:
            return
        for premise in step.premises:
            visit(premise)
        ordered.append(step)

    visit(conclusion)
    return ProofTrace(
        id=_derived_id(
            IdKind.PATH,
            "proof",
            activity.id,
            activity.version,
            theory.id,
            theory.version,
            conclusion,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        theory=theory.id,
        theory_version=theory.version,
        conclusion=conclusion,
        steps=tuple(ordered),
    )


def infer(
    theory: TheoryInput,
    profile: LogicProfile,
    activity: SymbolicActivity,
) -> EntailmentResult:
    """Classify one target under explicit bounded Horn-forward semantics.

    This baseline does not perform unification, quantification, defeasible
    reasoning, closed-world completion, or cross-logic translation.
    """

    if not isinstance(theory, TheoryInput):
        raise MalformedInputError("infer theory must be a TheoryInput")
    if not isinstance(profile, LogicProfile):
        raise MalformedInputError("infer profile must be a LogicProfile")
    if not isinstance(activity, SymbolicActivity):
        raise MalformedInputError("infer activity must be a SymbolicActivity")
    if profile.logic is not LogicKind.HORN_FORWARD:
        raise MalformedInputError("unsupported logic profile")
    input_provenance = {
        theory.provenance,
        profile.provenance,
        theory.graph.provenance,
        theory.context.provenance,
        *(model.provenance for model in theory.models),
    }
    if activity.provenance in input_provenance:
        raise MalformedInputError(
            "inference activity provenance must be distinct from input/profile provenance"
        )

    known = set(theory.facts)
    derivations: dict[Literal, ProofStep] = {}
    firings = 0
    changed = True
    while changed:
        changed = False
        for rule in theory.rules:
            if rule.conclusion in known or not all(
                item in known for item in rule.premises
            ):
                continue
            firings += 1
            if firings > profile.max_steps:
                raise ResourceLimitError(
                    f"symbolic inference exceeds profile max_steps={profile.max_steps}"
                )
            known.add(rule.conclusion)
            derivations[rule.conclusion] = ProofStep(
                rule=rule.name,
                premises=rule.premises,
                conclusion=rule.conclusion,
            )
            changed = True

    positive = theory.target in known
    negative_literal = theory.target.complement()
    negative = negative_literal in known
    positive_trace = (
        _trace(theory, activity, theory.target, derivations) if positive else None
    )
    negative_trace = (
        _trace(theory, activity, negative_literal, derivations) if negative else None
    )
    if positive and negative:
        status = EntailmentStatus.BOTH
    elif positive:
        status = EntailmentStatus.ENTAILED
    elif negative:
        status = EntailmentStatus.CONTRADICTED
    else:
        status = EntailmentStatus.UNKNOWN

    return EntailmentResult(
        id=_derived_id(
            IdKind.RESULT,
            "entailment",
            activity.id,
            activity.version,
            theory.id,
            theory.version,
            profile.id,
            profile.version,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        target=theory.claim,
        target_version=theory.claim_version,
        theory=theory.id,
        theory_version=theory.version,
        literal=theory.target,
        status=status,
        context=theory.context,
        graph=theory.graph.id,
        graph_version=theory.graph.version,
        model_revisions=tuple((model.id, model.version) for model in theory.models),
        activity=activity.id,
        method=activity.method,
        positive_trace=positive_trace,
        negative_trace=negative_trace,
        uncertainty=(
            "neither the target nor its explicit complement is derivable under the selected open-world profile"
            if status is EntailmentStatus.UNKNOWN
            else None
        ),
    )
