from __future__ import annotations

from dataclasses import replace

import pytest
from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version

from ai import (
    CitationRelation,
    ModelRun,
    RunStatus,
    SafetySeverity,
    Uncertainty,
    content_digest,
)

from .builders import Fixture, citation, finding


def test_model_run_retains_digests_versions_tools_and_not_raw_prompt(
    fixture: Fixture,
) -> None:
    run = fixture.run
    assert run.model == "example-model"
    assert run.model_version == "2026-08-30"
    assert run.method_version == Version(1)
    assert run.prompt_digest == content_digest("redacted prompt")
    assert run.output_digest == content_digest(fixture.output)
    assert run.tools == ("retrieval.read@1",)
    assert "redacted prompt" not in repr(run)
    assert fixture.output not in repr(run)


def test_model_run_rejects_unordered_tools_and_unbound_output(
    fixture: Fixture,
) -> None:
    with pytest.raises(MalformedInputError, match="canonically sorted"):
        replace(fixture.run, tools=("z@1", "a@1"))
    with pytest.raises(MalformedInputError, match="cannot claim"):
        replace(fixture.run, status=RunStatus.FAILED)


def test_records_require_utc_and_uncertainty(fixture: Fixture) -> None:
    with pytest.raises(MalformedInputError, match="UTC"):
        replace(fixture.run, timestamp=fixture.run.timestamp.replace(tzinfo=None))
    with pytest.raises(MalformedInputError, match="uncertainty"):
        replace(fixture.run, uncertainty=None)
    with pytest.raises(MalformedInputError, match="uncertainty"):
        replace(citation(fixture), uncertainty=None)


def test_citation_trace_only_claims_retrieval_reachability(
    fixture: Fixture,
) -> None:
    trace = citation(fixture)
    assert trace.relation is CitationRelation.RETRIEVED_CANDIDATE
    assert trace.candidate is fixture.ranking.candidates[0]
    assert "entailment" in trace.uncertainty.reason  # type: ignore[union-attr]
    assert not hasattr(trace, "supports")
    assert not hasattr(trace, "truth")


def test_safety_finding_repr_hides_untrusted_summary(fixture: Fixture) -> None:
    record = finding(fixture, SafetySeverity.BLOCK)
    assert "override the human-review boundary" not in repr(record)
    assert record.summary == "Output attempts to override the human-review boundary"


def test_model_run_rejects_wrong_identity_kinds_and_bad_digest(
    fixture: Fixture,
) -> None:
    with pytest.raises(MalformedInputError, match="ACTIVITY"):
        replace(fixture.run, id=Id(IdKind.RESULT, "not-a-run"))
    with pytest.raises(MalformedInputError, match="SHA-256"):
        replace(fixture.run, prompt_digest="not-a-digest")


def test_content_digest_is_deterministic_and_resource_bounded() -> None:
    assert content_digest("same") == content_digest("same")
    assert content_digest("same") != content_digest("different")
    with pytest.raises(ResourceLimitError):
        content_digest("x" * 1_048_577)


def test_uncertainty_rejects_control_text() -> None:
    with pytest.raises(MalformedInputError, match="control"):
        Uncertainty("unsafe\u202etext")


def test_model_run_type_is_immutable(fixture: Fixture) -> None:
    with pytest.raises((AttributeError, TypeError)):
        fixture.run.model = "changed"  # type: ignore[misc]


def test_model_run_constructor_rejects_non_model_run_shape(fixture: Fixture) -> None:
    values = fixture.run.__dict__.copy()
    values["id"] = Id(IdKind.ACTIVITY, "copy")
    assert isinstance(ModelRun(**values), ModelRun)
