"""Canonical review outcomes from persistent workbench claims and ballots."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from core import MalformedInputError, MissingProvenanceError
from evidence import EvidenceBearing
from provenance import ProvenanceAnchor
from validation import OutcomeStatus, PreScreenFlag, RevisionRef

from ceg import CEG, AnalysisStatus, ClaimContextMissingError, ResearchClaim
from ceg.community.panel import Ballot, evaluate


def _record(workbench: CEG) -> ResearchClaim:
    first = workbench.submit_claim(
        subject="The example file", predicate="contains", object="two rows"
    )
    scoped = workbench.add_context(
        first,
        {"format": "CSV without a header"},
        definitions={"format": "How records and header rows are counted."},
    )
    workbench.add_evidence(
        scoped,
        source="doi:sample/A",
        observation="Two records parsed",
        direction="support",
    )
    return workbench.get_claim(first)


def _trail(workbench: CEG, claim: ResearchClaim) -> tuple[ProvenanceAnchor, ...]:
    return tuple(
        anchor
        for revision in workbench.claim_history(claim)
        if revision.version <= claim.version
        for anchor in workbench.provenance_of(revision).anchors
    )


def _ballots(claim: ResearchClaim) -> tuple[Ballot, Ballot]:
    return (
        Ballot("kim", "supports", "Parsed the file.", claim.timestamp, 0.99),
        Ballot("sam", "supports", "Checked each row.", claim.timestamp, 0.2),
    )


def test_pinned_submission_and_stable_replay(tmp_path: Path) -> None:
    path = tmp_path / "panel.sqlite3"
    with CEG(path) as workbench:
        claim = _record(workbench)
        ballots = _ballots(claim)
        result = evaluate(claim, _trail(workbench, claim), "ana", ballots)
        assert result.status is OutcomeStatus.PROCEDURALLY_SUPPORTED
        assert result.policy.minimum_reviews == 2
        assert workbench.analyze(claim).status is AnalysisStatus.UNVERIFIED
        submission = result.submission
        assert submission.candidate.claim_version == claim.version
        assert submission.candidate.context == claim.context
        assert submission.candidate.provenance == claim.provenance
        assert submission.authors[0].agent.value == "ana"
        assert set(submission.flags) == {
            PreScreenFlag.NOVELTY_ABSTAINED,
            PreScreenFlag.NO_REASONING,
        }
        item = claim.evidence[0].evidence
        assert submission.evidence == (item,)
        assert submission.evidence_assessments[0].bearing is EvidenceBearing.SUPPORT
        for review in result.reviews:
            assert review.assignment.independence_attested
            assert review.evidence_considered == (RevisionRef(item.id, item.version),)

    with CEG(path) as reopened:
        pinned = reopened.get_claim(claim.id)
        trail = _trail(reopened, pinned)
        assert evaluate(pinned, trail[::-1], "ana", ballots[::-1]) == result
        assert evaluate(pinned, trail, "alex", ballots).id != result.id
        fresh = tuple(
            replace(vote, reviewer=f"new-{vote.reviewer}") for vote in ballots
        )
        new_result = evaluate(pinned, trail, "ana", fresh)
        assert new_result.submission == submission
        assert new_result.id != result.id
        first, second = ballots
        for changed in (
            replace(first, verdict="rejects"),
            replace(first, rationale="Different rationale"),
            replace(first, time=first.time + timedelta(seconds=1)),
            replace(first, confidence=0.7),
        ):
            assert evaluate(pinned, trail, "ana", (changed, second)).id != result.id


def test_dissent_confidence_and_abstention() -> None:
    with CEG() as workbench:
        claim = _record(workbench)
        trail = _trail(workbench, claim)
        first, second = _ballots(claim)
        opposed = replace(second, verdict="rejects")
        conflict = evaluate(claim, trail, "ana", (first, opposed))
        assert conflict.status is OutcomeStatus.CONTESTED
        assert len(conflict.dissent) == 2
        assert conflict.support_count == conflict.reject_count == 1
        assert (
            evaluate(
                claim, trail, "ana", (replace(first, verdict="rejects"), opposed)
            ).status
            is OutcomeStatus.PROCEDURALLY_REJECTED
        )
        uncertain = tuple(
            replace(ballot, verdict="abstain", confidence=None)
            for ballot in (first, second)
        )
        assert evaluate(claim, trail, "ana", uncertain).status is OutcomeStatus.ABSTAIN


def test_repeated_source_labels_do_not_become_independent() -> None:
    with CEG() as workbench:
        claim = _record(workbench)
        workbench.add_evidence(
            claim,
            source="https://doi.org/SAMPLE/a/",
            observation="Second reading",
            direction="support",
        )
        repeat = workbench.get_claim(claim)
        result = evaluate(repeat, _trail(workbench, repeat), "ana", _ballots(repeat))
        assert result.submission.dependence is None
        assert PreScreenFlag.MISSING_DEPENDENCE_ASSESSMENT in result.submission.flags
        workbench.add_evidence(
            repeat,
            source="Reprint",
            observation="Copy",
            copies=claim.evidence[0],
        )
        copy = workbench.get_claim(claim)
        result = evaluate(copy, _trail(workbench, copy), "ana", _ballots(copy))
        assert PreScreenFlag.DEPENDENT_EVIDENCE in result.submission.flags


def test_invalid_panels_and_missing_source_lineage_fail_closed() -> None:
    with CEG() as workbench:
        claim = _record(workbench)
        first, second = _ballots(claim)
        trail = _trail(workbench, claim)
        for votes in (
            (first,),
            (first, first),
            (first, replace(second, reviewer=" ANA ")),
        ):
            with pytest.raises(MalformedInputError):
                evaluate(claim, trail, "ana", votes)
        with pytest.raises(MalformedInputError):
            replace(second, rationale="hidden\u202etext")
        with pytest.raises(MalformedInputError):
            replace(first, confidence=None)
        with pytest.raises(MalformedInputError):
            replace(first, confidence=float("nan"))
        with pytest.raises(MalformedInputError):
            replace(first, time=first.time.replace(tzinfo=None))
        with pytest.raises(MissingProvenanceError):
            evaluate(claim, (), "ana", (first, second))
        with pytest.raises(MissingProvenanceError):
            evaluate(
                claim, workbench.provenance_of(claim).anchors, "ana", (first, second)
            )
        unscoped = workbench.claim_history(claim)[0]
        with pytest.raises(ClaimContextMissingError):
            evaluate(unscoped, trail, "ana", (first, second))
