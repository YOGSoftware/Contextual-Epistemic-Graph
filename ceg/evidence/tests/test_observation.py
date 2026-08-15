"""Value-type invariants for Observation."""

import pytest
from conftest import observation, prov, source
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from evidence import Observation, Uncertainty


def make_obs(id, provenance, artifact, label, **kw):
    return Observation(
        id=id,
        version=Version(1, 0, 0),
        provenance=provenance,
        artifact=artifact,
        label=label,
        **kw,
    )


class TestObservation:
    def test_valid_observation(self):
        obs = make_obs(observation("o1"), prov("p1"), source("s1"), "report observed")
        assert obs.id.kind is IdKind.OBSERVATION
        assert obs.artifact == source("s1")
        assert obs.label == "report observed"

    def test_entity_artifact_accepted(self):
        obs = make_obs(
            observation("o2"),
            prov("p1"),
            Id(IdKind.ENTITY, "experiment-1"),
            "null result observed",
        )
        assert obs.artifact.kind is IdKind.ENTITY

    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            make_obs(Id(IdKind.CLAIM, "c1"), prov("p1"), source("s1"), "bad")

    def test_artifact_must_be_source_or_entity(self):
        with pytest.raises(MalformedInputError):
            make_obs(observation("o3"), prov("p1"), Id(IdKind.CLAIM, "c1"), "bad")

    def test_empty_label_rejected(self):
        with pytest.raises(MalformedInputError):
            make_obs(observation("o4"), prov("p1"), source("s1"), "")

    def test_oversized_label_rejected(self):
        with pytest.raises(ResourceLimitError):
            make_obs(observation("o5"), prov("p1"), source("s1"), "x" * 1025)

    def test_missing_provenance_rejected(self):
        with pytest.raises(MissingProvenanceError):
            make_obs(observation("o6"), None, source("s1"), "bad")  # type: ignore[arg-type]

    def test_carries_uncertainty(self):
        obs = make_obs(
            observation("o7"),
            prov("p1"),
            source("s1"),
            "chronicle observed",
            uncertainty=Uncertainty("chronicles disagree"),
        )
        assert obs.uncertainty is not None
        assert obs.uncertainty.reason == "chronicles disagree"
