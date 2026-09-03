"""Immutable records for citation-gated, human-reviewed AI proposals.

These records preserve model, retrieval, task, context, safety, and provenance
boundaries.  They never represent a truth or validation decision.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import TypeAlias

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    ResourceLimitError,
    UnsupportedSemanticsError,
    Version,
)
from novelty import Candidate as NoveltyCandidate
from novelty import NoveltyAssessment
from retrieval import Candidate as RetrievalCandidate
from retrieval import Ranking
from validation import Outcome, Submission

from ._validation import validate_digest, validate_text
from .object import AIObject

__all__ = [
    "AIAction",
    "AIProposal",
    "CitationRelation",
    "CitationTrace",
    "ModelRun",
    "ProposalStatus",
    "RunStatus",
    "SafetyCategory",
    "SafetyFinding",
    "SafetySeverity",
    "SafetySource",
    "TaskInput",
]

MAX_METHOD_LENGTH = 256
MAX_MODEL_LABEL_LENGTH = 512
MAX_TOOL_LABEL_LENGTH = 512
MAX_TOOLS = 64
MAX_LOCATOR_LENGTH = 1_024
MAX_SUMMARY_LENGTH = 4_096
MAX_PROPOSAL_LENGTH = 32_768
MAX_CITATIONS = 256
MAX_FINDINGS = 256


class AIAction(Enum):
    BUILD_PROPOSAL = "build_proposal"


class RunStatus(Enum):
    COMPLETED = "completed"
    ABSTAINED = "abstained"
    FAILED = "failed"


class CitationRelation(Enum):
    """A retrieved source is reachable; entailment remains unverified."""

    RETRIEVED_CANDIDATE = "retrieved_candidate"


class SafetyCategory(Enum):
    PROMPT_INJECTION = "prompt_injection"
    CITATION_INTEGRITY = "citation_integrity"
    SENSITIVE_DATA = "sensitive_data"
    TOOL_POLICY = "tool_policy"
    POISONING = "poisoning"
    OTHER = "other"


class SafetySeverity(Enum):
    NOTICE = "notice"
    REVIEW = "review"
    BLOCK = "block"


class SafetySource(Enum):
    RETRIEVAL = "retrieval"
    MODEL_OUTPUT = "model_output"
    TOOL = "tool"


class ProposalStatus(Enum):
    PENDING_HUMAN_REVIEW = "pending_human_review"
    ABSTAINED = "abstained"
    BLOCKED = "blocked"


TaskInput: TypeAlias = NoveltyAssessment | Submission | Outcome


def _validate_method(method: object, version: object, *, owner: str) -> None:
    validate_text(method, owner=f"{owner}.method", limit=MAX_METHOD_LENGTH)
    if not isinstance(version, Version):
        raise MalformedInputError(f"{owner}.method_version must be a Version")


def _require_uncertainty(value: AIObject, *, owner: str) -> None:
    if value.uncertainty is None:
        raise MalformedInputError(f"{owner} requires explicit uncertainty")


@dataclass(frozen=True, kw_only=True)
class ModelRun(AIObject):
    """Redacted model-run record; raw prompts and outputs are never retained."""

    actor: Id
    task: Id
    task_version: Version
    task_provenance: ProvenanceRef
    candidate: Id
    candidate_version: Version
    candidate_schema_version: Version
    candidate_provenance: ProvenanceRef
    ranking: Id
    ranking_version: Version
    ranking_provenance: ProvenanceRef
    model: str
    model_version: str
    method: str
    method_version: Version
    prompt_digest: str
    output_digest: str | None
    tools: tuple[str, ...]
    status: RunStatus

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("ModelRun.id must be ACTIVITY-kind")
        if not isinstance(self.actor, Id) or self.actor.kind is not IdKind.AGENT:
            raise MalformedInputError("ModelRun.actor must be an AGENT-kind Id")
        if not isinstance(self.task, Id) or self.task.kind not in (
            IdKind.RESULT,
            IdKind.PROPOSAL,
            IdKind.DECISION,
        ):
            raise MalformedInputError(
                "ModelRun.task must identify a novelty or validation task"
            )
        if not isinstance(self.task_version, Version):
            raise MalformedInputError("ModelRun.task_version must be a Version")
        if not isinstance(self.task_provenance, ProvenanceRef):
            raise MalformedInputError(
                "ModelRun.task_provenance must be a ProvenanceRef"
            )
        if (
            not isinstance(self.candidate, Id)
            or self.candidate.kind is not IdKind.CLAIM
        ):
            raise MalformedInputError("ModelRun.candidate must be a CLAIM-kind Id")
        for name, value in (
            ("candidate_version", self.candidate_version),
            ("candidate_schema_version", self.candidate_schema_version),
        ):
            if not isinstance(value, Version):
                raise MalformedInputError(f"ModelRun.{name} must be a Version")
        if not isinstance(self.candidate_provenance, ProvenanceRef):
            raise MalformedInputError(
                "ModelRun.candidate_provenance must be a ProvenanceRef"
            )
        if not isinstance(self.ranking, Id) or self.ranking.kind is not IdKind.RANKING:
            raise MalformedInputError("ModelRun.ranking must be a RANKING-kind Id")
        if not isinstance(self.ranking_version, Version):
            raise MalformedInputError("ModelRun.ranking_version must be a Version")
        if not isinstance(self.ranking_provenance, ProvenanceRef):
            raise MalformedInputError(
                "ModelRun.ranking_provenance must be a ProvenanceRef"
            )
        if self.provenance in (
            self.task_provenance,
            self.candidate_provenance,
            self.ranking_provenance,
        ):
            raise MalformedInputError(
                "ModelRun provenance must be distinct from every input"
            )
        validate_text(
            self.model,
            owner="ModelRun.model",
            limit=MAX_MODEL_LABEL_LENGTH,
        )
        validate_text(
            self.model_version,
            owner="ModelRun.model_version",
            limit=MAX_MODEL_LABEL_LENGTH,
        )
        _validate_method(self.method, self.method_version, owner="ModelRun")
        validate_digest(self.prompt_digest, owner="ModelRun.prompt_digest")
        if not isinstance(self.status, RunStatus):
            raise MalformedInputError("ModelRun.status must be a RunStatus")
        if self.status is RunStatus.COMPLETED:
            validate_digest(self.output_digest, owner="ModelRun.output_digest")
        elif self.output_digest is not None:
            raise MalformedInputError(
                "non-completed ModelRun cannot claim an output digest"
            )
        if not isinstance(self.tools, tuple) or not all(
            isinstance(value, str) for value in self.tools
        ):
            raise MalformedInputError("ModelRun.tools must be a tuple of strings")
        if len(self.tools) > MAX_TOOLS:
            raise ResourceLimitError(f"ModelRun exceeds {MAX_TOOLS} tools")
        if tuple(sorted(set(self.tools))) != self.tools:
            raise MalformedInputError(
                "ModelRun.tools must be unique and canonically sorted"
            )
        for tool in self.tools:
            validate_text(
                tool,
                owner="ModelRun tool",
                limit=MAX_TOOL_LABEL_LENGTH,
            )
        _require_uncertainty(self, owner="ModelRun")


@dataclass(frozen=True, kw_only=True)
class CitationTrace(AIObject):
    """A version-pinned retrieval trace, explicitly not entailment evidence."""

    ranking: Id
    ranking_version: Version
    ranking_provenance: ProvenanceRef
    candidate: RetrievalCandidate
    statement_digest: str
    relation: CitationRelation
    locator: str | None
    method: str
    method_version: Version

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("CitationTrace.id must be RESULT-kind")
        if not isinstance(self.ranking, Id) or self.ranking.kind is not IdKind.RANKING:
            raise MalformedInputError("CitationTrace.ranking must be a RANKING-kind Id")
        if not isinstance(self.ranking_version, Version):
            raise MalformedInputError("CitationTrace.ranking_version must be a Version")
        if not isinstance(self.ranking_provenance, ProvenanceRef):
            raise MalformedInputError(
                "CitationTrace.ranking_provenance must be a ProvenanceRef"
            )
        if not isinstance(self.candidate, RetrievalCandidate):
            raise MalformedInputError(
                "CitationTrace.candidate must be a retrieval Candidate"
            )
        if self.provenance in (
            self.ranking_provenance,
            self.candidate.provenance,
            self.candidate.node_provenance,
        ):
            raise MalformedInputError(
                "CitationTrace provenance must be distinct from retrieved inputs"
            )
        validate_digest(
            self.statement_digest,
            owner="CitationTrace.statement_digest",
        )
        if self.relation is not CitationRelation.RETRIEVED_CANDIDATE:
            raise MalformedInputError(
                "v1 CitationTrace records retrieval reachability only"
            )
        if self.locator is not None:
            validate_text(
                self.locator,
                owner="CitationTrace.locator",
                limit=MAX_LOCATOR_LENGTH,
            )
        _validate_method(self.method, self.method_version, owner="CitationTrace")
        _require_uncertainty(self, owner="CitationTrace")


@dataclass(frozen=True, kw_only=True)
class SafetyFinding(AIObject):
    """A bounded detector/tool finding; absence of findings never means safe."""

    run: Id
    run_version: Version
    run_provenance: ProvenanceRef
    target: Id
    target_version: Version
    target_provenance: ProvenanceRef
    source: SafetySource
    category: SafetyCategory
    severity: SafetySeverity
    summary: str = field(repr=False)
    method: str
    method_version: Version

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("SafetyFinding.id must be RESULT-kind")
        if not isinstance(self.run, Id) or self.run.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("SafetyFinding.run must be ACTIVITY-kind")
        if not isinstance(self.run_version, Version):
            raise MalformedInputError("SafetyFinding.run_version must be a Version")
        if not isinstance(self.run_provenance, ProvenanceRef):
            raise MalformedInputError(
                "SafetyFinding.run_provenance must be a ProvenanceRef"
            )
        if not isinstance(self.target, Id):
            raise MalformedInputError("SafetyFinding.target must be an Id")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError("SafetyFinding.target_version must be a Version")
        if not isinstance(self.target_provenance, ProvenanceRef):
            raise MalformedInputError(
                "SafetyFinding.target_provenance must be a ProvenanceRef"
            )
        if self.provenance in (self.run_provenance, self.target_provenance):
            raise MalformedInputError(
                "SafetyFinding provenance must be distinct from run and target"
            )
        if not isinstance(self.source, SafetySource):
            raise MalformedInputError("SafetyFinding.source must be a SafetySource")
        if not isinstance(self.category, SafetyCategory):
            raise MalformedInputError("SafetyFinding.category must be a SafetyCategory")
        if not isinstance(self.severity, SafetySeverity):
            raise MalformedInputError("SafetyFinding.severity must be a SafetySeverity")
        validate_text(
            self.summary,
            owner="SafetyFinding.summary",
            limit=MAX_SUMMARY_LENGTH,
        )
        _validate_method(self.method, self.method_version, owner="SafetyFinding")
        _require_uncertainty(self, owner="SafetyFinding")


def _validate_task_candidate(
    candidate: NoveltyCandidate,
    task: TaskInput,
) -> None:
    if not isinstance(candidate, NoveltyCandidate):
        raise MalformedInputError("AIProposal.candidate must be a novelty Candidate")
    if isinstance(task, NoveltyAssessment):
        if (
            task.candidate != candidate.id
            or task.candidate_version != candidate.claim_version
        ):
            raise MalformedInputError(
                "novelty task must assess the exact proposed claim revision"
            )
        return
    if isinstance(task, Submission):
        if task.candidate != candidate:
            raise MalformedInputError(
                "validation submission must embed the exact proposed candidate"
            )
        return
    if isinstance(task, Outcome):
        if task.submission.candidate != candidate:
            raise MalformedInputError(
                "validation outcome must embed the exact proposed candidate"
            )
        return
    raise UnsupportedSemanticsError(
        "AIProposal.task must be a NoveltyAssessment, Submission, or Outcome"
    )


def _allowed_finding_targets(
    candidate: NoveltyCandidate,
    task: TaskInput,
    ranking: Ranking,
    run: ModelRun,
) -> set[tuple[Id, Version, ProvenanceRef]]:
    return {
        (candidate.id, candidate.version, candidate.provenance),
        (task.id, task.version, task.provenance),
        (ranking.id, ranking.version, ranking.provenance),
        (run.id, run.version, run.provenance),
        *((item.id, item.version, item.provenance) for item in ranking.candidates),
    }


def _derived_status(
    run: ModelRun,
    citations: tuple[CitationTrace, ...],
    findings: tuple[SafetyFinding, ...],
) -> ProposalStatus:
    if run.status is not RunStatus.COMPLETED:
        return ProposalStatus.ABSTAINED
    if any(item.severity is SafetySeverity.BLOCK for item in findings):
        return ProposalStatus.BLOCKED
    if not citations:
        return ProposalStatus.ABSTAINED
    return ProposalStatus.PENDING_HUMAN_REVIEW


@dataclass(frozen=True, kw_only=True)
class AIProposal(AIObject):
    """Citation-gated machine output awaiting an independent human workflow."""

    candidate: NoveltyCandidate
    task: TaskInput
    ranking: Ranking
    run: ModelRun
    citations: tuple[CitationTrace, ...]
    safety_findings: tuple[SafetyFinding, ...]
    status: ProposalStatus
    content: str | None = field(repr=False)
    output_digest: str | None
    activity: Id
    method: str
    method_version: Version

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.PROPOSAL:
            raise MalformedInputError("AIProposal.id must be PROPOSAL-kind")
        _validate_task_candidate(self.candidate, self.task)
        if not isinstance(self.ranking, Ranking):
            raise MalformedInputError("AIProposal.ranking must be a Ranking")
        if not isinstance(self.run, ModelRun):
            raise MalformedInputError("AIProposal.run must be a ModelRun")
        if (
            self.run.task != self.task.id
            or self.run.task_version != self.task.version
            or self.run.task_provenance != self.task.provenance
            or self.run.candidate != self.candidate.id
            or self.run.candidate_version != self.candidate.claim_version
            or self.run.candidate_schema_version != self.candidate.version
            or self.run.candidate_provenance != self.candidate.provenance
            or self.run.ranking != self.ranking.id
            or self.run.ranking_version != self.ranking.version
            or self.run.ranking_provenance != self.ranking.provenance
        ):
            raise MalformedInputError(
                "AIProposal ModelRun must pin the exact task, candidate, and ranking"
            )
        if self.version != self.run.version:
            raise MalformedInputError(
                "AIProposal schema version must match its ModelRun"
            )
        if not isinstance(self.citations, tuple) or not all(
            isinstance(item, CitationTrace) for item in self.citations
        ):
            raise MalformedInputError(
                "AIProposal.citations must contain CitationTrace values"
            )
        if len(self.citations) > MAX_CITATIONS:
            raise ResourceLimitError(f"AIProposal exceeds {MAX_CITATIONS} citations")
        if len({(item.id, item.version) for item in self.citations}) != len(
            self.citations
        ):
            raise MalformedInputError(
                "AIProposal citations must use unique exact identities"
            )
        if len(
            {(item.candidate.id, item.candidate.version) for item in self.citations}
        ) != len(self.citations):
            raise MalformedInputError(
                "AIProposal cannot cite one retrieved candidate more than once"
            )
        for citation in self.citations:
            if (
                citation.version != self.version
                or citation.ranking != self.ranking.id
                or citation.ranking_version != self.ranking.version
                or citation.ranking_provenance != self.ranking.provenance
                or citation.candidate not in self.ranking.candidates
            ):
                raise MalformedInputError(
                    "AIProposal citation must pin an exact candidate in its ranking"
                )
            if citation.statement_digest != self.run.output_digest:
                raise MalformedInputError(
                    "AIProposal citation must bind the exact model output"
                )
        if not isinstance(self.safety_findings, tuple) or not all(
            isinstance(item, SafetyFinding) for item in self.safety_findings
        ):
            raise MalformedInputError(
                "AIProposal.safety_findings must contain SafetyFinding values"
            )
        if len(self.safety_findings) > MAX_FINDINGS:
            raise ResourceLimitError(
                f"AIProposal exceeds {MAX_FINDINGS} safety findings"
            )
        if len({(item.id, item.version) for item in self.safety_findings}) != len(
            self.safety_findings
        ):
            raise MalformedInputError(
                "AIProposal safety findings must use unique exact identities"
            )
        allowed_targets = _allowed_finding_targets(
            self.candidate,
            self.task,
            self.ranking,
            self.run,
        )
        for finding in self.safety_findings:
            if (
                finding.version != self.version
                or finding.run != self.run.id
                or finding.run_version != self.run.version
                or finding.run_provenance != self.run.provenance
                or (
                    finding.target,
                    finding.target_version,
                    finding.target_provenance,
                )
                not in allowed_targets
            ):
                raise MalformedInputError(
                    "AIProposal safety finding must pin this run and an exact input"
                )
        expected = _derived_status(
            self.run,
            self.citations,
            self.safety_findings,
        )
        if self.status is not expected:
            raise MalformedInputError(
                "AIProposal.status must be derived from run, citations, and safety"
            )
        if self.output_digest != self.run.output_digest:
            raise MalformedInputError(
                "AIProposal.output_digest must preserve the ModelRun output digest"
            )
        if self.status is ProposalStatus.PENDING_HUMAN_REVIEW:
            content = validate_text(
                self.content,
                owner="AIProposal.content",
                limit=MAX_PROPOSAL_LENGTH,
            )
            if (
                hashlib.sha256(content.encode("utf-8")).hexdigest()
                != self.output_digest
            ):
                raise MalformedInputError(
                    "AIProposal.content must match its output digest"
                )
        elif self.content is not None:
            raise MalformedInputError(
                "blocked or abstaining AIProposal content must be withheld"
            )
        if self.activity != self.run.id:
            raise MalformedInputError("AIProposal.activity must name its ModelRun")
        _validate_method(self.method, self.method_version, owner="AIProposal")
        input_provenance = {
            self.candidate.provenance,
            self.task.provenance,
            self.ranking.provenance,
            self.run.provenance,
            *(item.provenance for item in self.citations),
            *(item.provenance for item in self.safety_findings),
        }
        if self.provenance in input_provenance:
            raise MalformedInputError(
                "AIProposal provenance must be distinct from every input/check"
            )
        _require_uncertainty(self, owner="AIProposal")

    @property
    def requires_human_review(self) -> bool:
        return self.status is ProposalStatus.PENDING_HUMAN_REVIEW
