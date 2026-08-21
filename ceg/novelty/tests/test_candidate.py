"""Candidate/envelope validation and immutable value semantics."""

from dataclasses import FrozenInstanceError, replace

import pytest
from conftest import NOW, candidate, context_record, dimension, prov
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from novelty import Uncertainty


def test_candidate_preserves_claim_context_revision_and_provenance():
    context = context_record("scope", dimension("place", "A"))
    record = candidate("claim", context=context, claim_version=Version(3))

    assert record.id == Id(IdKind.CLAIM, "claim")
    assert record.claim_version == Version(3)
    assert record.context is context
    assert record.provenance == prov("candidate:claim")
    assert record.timestamp == NOW


def test_candidate_is_immutable():
    record = candidate("claim")
    with pytest.raises(FrozenInstanceError):
        record.proposition = "changed"  # type: ignore[misc]


@pytest.mark.parametrize("value", ["", "   ", "bad\ntext", "bad\u200btext"])
def test_candidate_rejects_blank_or_control_proposition(value):
    with pytest.raises(MalformedInputError):
        candidate("claim", proposition=value)


def test_candidate_bounds_untrusted_proposition():
    with pytest.raises(ResourceLimitError):
        candidate("claim", proposition="x" * 4097)


def test_candidate_requires_claim_identity():
    with pytest.raises(MalformedInputError, match="CLAIM-kind"):
        replace(candidate("claim"), id=Id(IdKind.EVIDENCE, "claim"))


def test_candidate_requires_claim_version():
    with pytest.raises(MalformedInputError, match="claim_version"):
        replace(candidate("claim"), claim_version=1)  # type: ignore[arg-type]


def test_candidate_requires_context():
    with pytest.raises(MalformedInputError, match="Context"):
        replace(candidate("claim"), context="scope")  # type: ignore[arg-type]


def test_candidate_requires_provenance():
    with pytest.raises(MissingProvenanceError):
        replace(candidate("claim"), provenance=None)  # type: ignore[arg-type]


def test_candidate_requires_timezone_aware_timestamp():
    with pytest.raises(MalformedInputError, match="timezone-aware"):
        replace(candidate("claim"), timestamp=NOW.replace(tzinfo=None))


@pytest.mark.parametrize("reason", ["", "   ", "bad\nreason", "bad\u2060reason"])
def test_uncertainty_rejects_blank_or_control_text(reason):
    with pytest.raises(MalformedInputError):
        Uncertainty(reason)


def test_uncertainty_is_bounded():
    with pytest.raises(ResourceLimitError):
        Uncertainty("x" * 1025)


def test_candidate_accepts_explicit_uncertainty_without_claiming_truth():
    record = replace(candidate("claim"), uncertainty=Uncertainty("meaning unresolved"))
    assert str(record.uncertainty) == "uncertain: meaning unresolved"


def test_candidate_rejects_non_uncertainty_value():
    with pytest.raises(MalformedInputError, match="Uncertainty"):
        replace(candidate("claim"), uncertainty="certain")  # type: ignore[arg-type]
