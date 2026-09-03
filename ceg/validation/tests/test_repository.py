from dataclasses import replace

import pytest
from conftest import LineageFixture, submission_record
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from validation import InMemoryValidationRepository


def test_exact_latest_history_and_idempotent_replay():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    repository = InMemoryValidationRepository()
    repository.append(submission)
    repository.append(submission)
    assert repository.get_exact(submission.id, submission.version) == submission
    assert repository.latest(submission.id) == submission
    assert repository.history(submission.id) == (submission,)
    assert repository.get_exact(submission.id, Version(9)) is None


def test_history_is_monotonic_and_conflicting_replay_is_adversarial():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    repository = InMemoryValidationRepository()
    repository.append(submission)
    conflicting = replace(submission, method="tampered-method")
    with pytest.raises(AdversarialInputError):
        repository.append(conflicting)
    newer = replace(submission, version=Version(3))
    repository.append(newer)
    with pytest.raises(StaleVersionError):
        repository.append(replace(submission, version=Version(2)))
    assert repository.history(submission.id) == (submission, newer)


def test_repository_capacity_and_lookup_validation():
    lineage = LineageFixture.create()
    repository = InMemoryValidationRepository(capacity=1)
    first = submission_record(lineage)
    repository.append(first)
    with pytest.raises(ResourceLimitError):
        repository.append(
            replace(first, id=Id(IdKind.PROPOSAL, "different-submission"))
        )
    with pytest.raises(MalformedInputError):
        repository.latest("bad")  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        InMemoryValidationRepository(capacity=0)


def test_repository_rejects_non_validation_records():
    repository = InMemoryValidationRepository()
    with pytest.raises(MalformedInputError):
        repository.append(Id(IdKind.CLAIM, "not-a-record"))  # type: ignore[arg-type]
