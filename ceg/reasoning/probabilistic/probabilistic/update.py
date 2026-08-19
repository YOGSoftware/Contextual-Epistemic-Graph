"""Dependence-aware binary Bayesian update baseline."""

from __future__ import annotations

import hashlib

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
)
from evidence import DependenceAssessment, DependenceRelation

from .domain import (
    MAX_EVIDENCE,
    BeliefModel,
    Distribution,
    EvidenceLikelihood,
    ProbabilityActivity,
    UpdateResult,
    UpdateStatus,
)


def _result_id(prefix: str, *parts: object) -> Id:
    digest = hashlib.sha256("\x1f".join(map(str, parts)).encode()).hexdigest()
    return Id(IdKind.RESULT, f"{prefix}:{digest}")


def update_belief(
    belief: BeliefModel,
    likelihoods: tuple[EvidenceLikelihood, ...],
    dependence: DependenceAssessment,
    activity: ProbabilityActivity,
) -> UpdateResult:
    """Update a binary belief only when assessed evidence is independent.

    Likelihoods are caller-specified model inputs, not values inferred from an
    evidence direction. Dependent or under-specified sets produce abstention.
    """

    if not isinstance(belief, BeliefModel):
        raise MalformedInputError("update_belief belief must be a BeliefModel")
    if not isinstance(likelihoods, tuple) or not all(
        isinstance(item, EvidenceLikelihood) for item in likelihoods
    ):
        raise MalformedInputError("likelihoods must be a tuple of EvidenceLikelihood")
    if len(likelihoods) > MAX_EVIDENCE:
        raise ResourceLimitError(f"update_belief exceeds {MAX_EVIDENCE} evidence items")
    if not isinstance(dependence, DependenceAssessment):
        raise MalformedInputError("dependence must be a DependenceAssessment")
    if not isinstance(activity, ProbabilityActivity):
        raise MalformedInputError("activity must be a ProbabilityActivity")
    if activity.provenance in (
        belief.provenance,
        belief.context.provenance,
        belief.model.provenance,
        dependence.provenance,
    ):
        raise MalformedInputError(
            "update activity provenance must be distinct from inputs"
        )

    revisions = tuple((item.evidence.id, item.evidence.version) for item in likelihoods)
    if len(set(revisions)) != len(revisions):
        raise AdversarialInputError(
            "duplicate evidence revision would be double-counted"
        )
    if any(item.evidence.claim != belief.target for item in likelihoods):
        raise MalformedInputError("all evidence must bear on the belief target")
    assessed = tuple(zip(dependence.items, dependence.item_versions, strict=True))
    if set(assessed) != set(revisions):
        raise MalformedInputError(
            "dependence assessment must cover the exact evidence revisions"
        )
    if any(activity.provenance == item.evidence.provenance for item in likelihoods):
        raise MalformedInputError(
            "update activity provenance must be distinct from evidence"
        )

    result_id = _result_id(
        "belief-update",
        activity.id,
        activity.version,
        belief.id,
        belief.version,
        dependence.id,
        dependence.version,
        tuple(
            (item.evidence.id, item.evidence.version, item.if_true, item.if_false)
            for item in likelihoods
        ),
    )

    def make(
        posterior: Distribution | None,
        status: UpdateStatus,
        uncertainty: str | None = None,
    ) -> UpdateResult:
        return UpdateResult(
            id=result_id,
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            target=belief.target,
            target_version=belief.target_version,
            belief_model=belief.id,
            belief_model_version=belief.version,
            context=belief.context,
            model_revision=(belief.model.id, belief.model.version),
            prior=belief.prior,
            posterior=posterior,
            evidence_revisions=revisions,
            dependence=(dependence.id, dependence.version),
            status=status,
            activity=activity.id,
            method=activity.method,
            uncertainty=uncertainty,
        )

    if not likelihoods:
        return make(
            None,
            UpdateStatus.UNDERSPECIFIED,
            "no likelihood-bearing evidence was supplied",
        )
    if dependence.relation is not DependenceRelation.INDEPENDENT:
        return make(
            None,
            UpdateStatus.UNDERSPECIFIED,
            "evidence independence is not established; refusing to double-count",
        )

    probability = belief.prior.probability("true")
    for item in likelihoods:
        numerator = probability * item.if_true
        denominator = numerator + (1.0 - probability) * item.if_false
        if denominator == 0.0:
            return make(
                None,
                UpdateStatus.UNDERSPECIFIED,
                "the supplied likelihood model assigns zero probability to the observation",
            )
        probability = numerator / denominator
    posterior = Distribution(("true", "false"), (probability, 1.0 - probability))
    return make(posterior, UpdateStatus.UPDATED)
