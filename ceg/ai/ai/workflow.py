"""Authorized construction of citation-gated AI proposals."""

from __future__ import annotations

import hashlib
from dataclasses import fields, is_dataclass
from datetime import datetime

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)
from novelty import Candidate as NoveltyCandidate
from retrieval import Ranking

from ._validation import validate_text
from .domain import (
    MAX_CITATIONS,
    MAX_FINDINGS,
    MAX_PROPOSAL_LENGTH,
    AIAction,
    AIProposal,
    CitationTrace,
    ModelRun,
    ProposalStatus,
    RunStatus,
    SafetyFinding,
    TaskInput,
    _allowed_finding_targets,
    _derived_status,
    _validate_task_candidate,
)
from .errors import AuthorizationError
from .ports import AuthorizationPort, ProvenanceResolver
from .uncertainty import Uncertainty

__all__ = ["build_proposal", "content_digest"]

MAX_DIGEST_INPUT_BYTES = 1_048_576
MAX_PROVENANCE_REFS = 10_000


def content_digest(value: str) -> str:
    """Hash untrusted content without retaining it in a model-run record."""

    if not isinstance(value, str):
        raise MalformedInputError("content_digest value must be a str")
    encoded = value.encode("utf-8")
    if len(encoded) > MAX_DIGEST_INPUT_BYTES:
        raise ResourceLimitError(
            f"content_digest input exceeds {MAX_DIGEST_INPUT_BYTES} bytes"
        )
    return hashlib.sha256(encoded).hexdigest()


def _authorize(
    authority: AuthorizationPort,
    run: ModelRun,
    task: TaskInput,
) -> None:
    allows = getattr(authority, "allows", None)
    if not callable(allows):
        raise MalformedInputError("authority must implement AuthorizationPort")
    decision = allows(run.actor, AIAction.BUILD_PROPOSAL, task.id)
    if not isinstance(decision, bool):
        raise MalformedInputError("authorization decisions must be bool")
    if not decision:
        raise AuthorizationError(
            f"actor {run.actor} is not authorized to build an AI proposal"
        )


def _collect_provenance(value: object) -> tuple[ProvenanceRef, ...]:
    found: list[ProvenanceRef] = []
    visited: set[int] = set()

    def visit(item: object) -> None:
        if isinstance(item, ProvenanceRef):
            found.append(item)
            if len(found) > MAX_PROVENANCE_REFS:
                raise ResourceLimitError(
                    f"AI input exceeds {MAX_PROVENANCE_REFS} provenance references"
                )
            return
        if isinstance(item, tuple):
            marker = id(item)
            if marker in visited:
                return
            visited.add(marker)
            for member in item:
                visit(member)
            return
        if is_dataclass(item) and not isinstance(item, type):
            marker = id(item)
            if marker in visited:
                return
            visited.add(marker)
            for field in fields(item):
                visit(getattr(item, field.name))

    visit(value)
    return tuple(dict.fromkeys(found))


def _resolve(
    resolver: ProvenanceResolver,
    values: tuple[object, ...],
) -> None:
    latest_anchor = getattr(resolver, "latest_anchor", None)
    if not callable(latest_anchor):
        raise MalformedInputError("provenance must implement ProvenanceResolver")
    refs = tuple(
        dict.fromkeys(
            reference for value in values for reference in _collect_provenance(value)
        )
    )
    for reference in refs:
        anchor = latest_anchor(reference.record)
        if anchor is None:
            raise MissingProvenanceError(
                f"unresolved AI provenance anchor: {reference.record}"
            )
        if getattr(anchor, "id", None) != reference.record:
            raise MalformedInputError(
                "provenance resolver returned an anchor for the wrong identity"
            )


def _validate_inputs(
    candidate: NoveltyCandidate,
    task: TaskInput,
    ranking: Ranking,
    run: ModelRun,
) -> None:
    _validate_task_candidate(candidate, task)
    if not isinstance(ranking, Ranking):
        raise MalformedInputError("ranking must be a retrieval Ranking")
    if not isinstance(run, ModelRun):
        raise MalformedInputError("run must be a ModelRun")
    if (
        run.task != task.id
        or run.task_version != task.version
        or run.task_provenance != task.provenance
        or run.candidate != candidate.id
        or run.candidate_version != candidate.claim_version
        or run.candidate_schema_version != candidate.version
        or run.candidate_provenance != candidate.provenance
        or run.ranking != ranking.id
        or run.ranking_version != ranking.version
        or run.ranking_provenance != ranking.provenance
    ):
        raise MalformedInputError(
            "ModelRun must pin the exact task, candidate, and ranking"
        )


def _validate_checks(
    ranking: Ranking,
    run: ModelRun,
    candidate: NoveltyCandidate,
    task: TaskInput,
    citations: tuple[CitationTrace, ...],
    findings: tuple[SafetyFinding, ...],
) -> None:
    if not isinstance(citations, tuple) or not all(
        isinstance(item, CitationTrace) for item in citations
    ):
        raise MalformedInputError("citations must contain CitationTrace values")
    if len(citations) > MAX_CITATIONS:
        raise ResourceLimitError(f"citations exceed {MAX_CITATIONS}")
    if len({(item.id, item.version) for item in citations}) != len(citations):
        raise AdversarialInputError("citation replay cannot be counted twice")
    if len({(item.candidate.id, item.candidate.version) for item in citations}) != len(
        citations
    ):
        raise AdversarialInputError(
            "one retrieved candidate cannot be cited more than once"
        )
    for citation in citations:
        if (
            citation.version != run.version
            or citation.ranking != ranking.id
            or citation.ranking_version != ranking.version
            or citation.ranking_provenance != ranking.provenance
            or citation.candidate not in ranking.candidates
        ):
            raise AdversarialInputError(
                "citation is not an exact member of the supplied ranking"
            )
        if citation.statement_digest != run.output_digest:
            raise AdversarialInputError("citation does not bind the exact model output")
    if not isinstance(findings, tuple) or not all(
        isinstance(item, SafetyFinding) for item in findings
    ):
        raise MalformedInputError("safety_findings must contain SafetyFinding values")
    if len(findings) > MAX_FINDINGS:
        raise ResourceLimitError(f"safety_findings exceed {MAX_FINDINGS}")
    if len({(item.id, item.version) for item in findings}) != len(findings):
        raise AdversarialInputError("safety finding replay cannot be counted twice")
    allowed_targets = _allowed_finding_targets(candidate, task, ranking, run)
    for finding in findings:
        if (
            finding.version != run.version
            or finding.run != run.id
            or finding.run_version != run.version
            or finding.run_provenance != run.provenance
            or (
                finding.target,
                finding.target_version,
                finding.target_provenance,
            )
            not in allowed_targets
        ):
            raise AdversarialInputError(
                "safety finding does not bind this run and an exact input"
            )


def _proposal_id(
    task: TaskInput,
    ranking: Ranking,
    run: ModelRun,
    citations: tuple[CitationTrace, ...],
    findings: tuple[SafetyFinding, ...],
    status: ProposalStatus,
) -> Id:
    digest = hashlib.sha256(
        repr(
            (
                task.id,
                task.version,
                ranking.id,
                ranking.version,
                run.id,
                run.version,
                run.output_digest,
                tuple((item.id, item.version) for item in citations),
                tuple((item.id, item.version) for item in findings),
                status,
            )
        ).encode("utf-8")
    ).hexdigest()
    return Id(IdKind.PROPOSAL, f"ai-proposal:{digest}")


def _uncertainty(
    status: ProposalStatus,
    run: ModelRun,
) -> Uncertainty:
    if status is ProposalStatus.BLOCKED:
        reason = (
            "model output was withheld because a supplied safety check produced "
            "a blocking finding; detector coverage remains incomplete"
        )
    elif run.status is not RunStatus.COMPLETED:
        reason = (
            "the model run did not complete with output; no machine proposal is "
            "available"
        )
    elif status is ProposalStatus.ABSTAINED:
        reason = (
            "model output had no version-pinned retrieved citation; the module "
            "abstains instead of presenting unsupported text"
        )
    else:
        reason = (
            "machine-generated text requires human review; retrieved citations "
            "establish reachability, not entailment or truth"
        )
    return Uncertainty(reason)


def build_proposal(
    candidate: NoveltyCandidate,
    task: TaskInput,
    ranking: Ranking,
    run: ModelRun,
    generated_text: str | None,
    citations: tuple[CitationTrace, ...],
    safety_findings: tuple[SafetyFinding, ...],
    *,
    provenance: ProvenanceRef,
    timestamp: datetime,
    method: str,
    method_version: Version,
    authority: AuthorizationPort,
    provenance_resolver: ProvenanceResolver,
) -> AIProposal:
    """Record a proposal or conservative abstention; never a validation result."""

    _validate_inputs(candidate, task, ranking, run)
    _authorize(authority, run, task)
    _validate_checks(
        ranking,
        run,
        candidate,
        task,
        citations,
        safety_findings,
    )
    safe_text: str | None = None
    if run.status is RunStatus.COMPLETED:
        safe_text = validate_text(
            generated_text,
            owner="generated_text",
            limit=MAX_PROPOSAL_LENGTH,
        )
        if content_digest(safe_text) != run.output_digest:
            raise AdversarialInputError(
                "generated_text does not match the ModelRun output digest"
            )
    elif generated_text is not None:
        raise MalformedInputError(
            "a non-completed ModelRun cannot supply generated_text"
        )
    _resolve(
        provenance_resolver,
        (
            candidate,
            task,
            ranking,
            run,
            citations,
            safety_findings,
            provenance,
        ),
    )
    status = _derived_status(run, citations, safety_findings)
    content = safe_text if status is ProposalStatus.PENDING_HUMAN_REVIEW else None
    return AIProposal(
        id=_proposal_id(
            task,
            ranking,
            run,
            citations,
            safety_findings,
            status,
        ),
        version=run.version,
        provenance=provenance,
        timestamp=timestamp,
        uncertainty=_uncertainty(status, run),
        candidate=candidate,
        task=task,
        ranking=ranking,
        run=run,
        citations=citations,
        safety_findings=safety_findings,
        status=status,
        content=content,
        output_digest=run.output_digest,
        activity=run.id,
        method=method,
        method_version=method_version,
    )
