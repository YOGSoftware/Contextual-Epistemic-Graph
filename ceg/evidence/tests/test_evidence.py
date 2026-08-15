"""Value-type invariants for Evidence."""

import pytest
from conftest import claim, evidence_id, link, observation, prov, source
from core import IdKind, MalformedInputError, ResourceLimitError, Version

from evidence import Evidence, EvidenceDirection, Uncertainty


def make_evidence(id, observation_id, claim_id, src, label="evidence item", **kw):
    return Evidence(
        id=id,
        version=Version(1, 0, 0),
        provenance=prov("p1"),
        observation=observation_id,
        observation_version=kw.pop("observation_version", Version(1)),
        claim=claim_id,
        link=link(id, src),
        label=label,
        **kw,
    )


class TestEvidence:
    def test_valid_evidence(self):
        eid = evidence_id("e1")
        obs = observation("o1")
        cl = claim("c1")
        src = source("s1")
        ev = make_evidence(eid, obs, cl, src)
        assert ev.id.kind is IdKind.EVIDENCE
        assert ev.observation == obs
        assert ev.observation_version == Version(1)
        assert ev.claim == cl
        assert ev.link.source == src
        assert ev.direction is None
        assert ev.label == "evidence item"

    def test_declared_direction_accepted(self):
        ev = make_evidence(
            evidence_id("e2"),
            observation("o1"),
            claim("c1"),
            source("s1"),
            direction=EvidenceDirection.SUPPORT,
        )
        assert ev.direction is EvidenceDirection.SUPPORT

    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            make_evidence(claim("c1"), observation("o1"), claim("c1"), source("s1"))

    def test_observation_must_be_observation_kind(self):
        with pytest.raises(MalformedInputError):
            make_evidence(evidence_id("e3"), claim("c1"), claim("c1"), source("s1"))

    def test_observation_version_is_required(self):
        with pytest.raises(MalformedInputError, match="observation_version"):
            make_evidence(
                evidence_id("e3-version"),
                observation("o1"),
                claim("c1"),
                source("s1"),
                observation_version="1",  # type: ignore[arg-type]
            )

    def test_claim_must_be_claim_kind(self):
        with pytest.raises(MalformedInputError):
            make_evidence(
                evidence_id("e4"), observation("o1"), observation("o1"), source("s1")
            )

    def test_link_item_must_match_evidence_id(self):
        eid = evidence_id("e5")
        with pytest.raises(MalformedInputError):
            Evidence(
                id=eid,
                version=Version(1, 0, 0),
                provenance=prov("p1"),
                observation=observation("o1"),
                observation_version=Version(1),
                claim=claim("c1"),
                link=link(evidence_id("other"), source("s1")),
                label="bad",
            )

    def test_link_must_be_source_link(self):
        eid = evidence_id("e6")
        with pytest.raises(MalformedInputError):
            Evidence(
                id=eid,
                version=Version(1, 0, 0),
                provenance=prov("p1"),
                observation=observation("o1"),
                observation_version=Version(1),
                claim=claim("c1"),
                link="not-a-link",  # type: ignore[arg-type]
                label="bad",
            )

    def test_direction_must_be_enum(self):
        with pytest.raises(MalformedInputError):
            make_evidence(
                evidence_id("e7"),
                observation("o1"),
                claim("c1"),
                source("s1"),
                direction="support",  # type: ignore[arg-type]
            )

    def test_empty_label_rejected(self):
        with pytest.raises(MalformedInputError):
            make_evidence(
                evidence_id("e8"),
                observation("o1"),
                claim("c1"),
                source("s1"),
                label="",
            )

    def test_oversized_label_rejected(self):
        with pytest.raises(ResourceLimitError):
            make_evidence(
                evidence_id("e9"),
                observation("o1"),
                claim("c1"),
                source("s1"),
                label="x" * 1025,
            )

    def test_carries_uncertainty(self):
        ev = make_evidence(
            evidence_id("e10"),
            observation("o1"),
            claim("c1"),
            source("s1"),
            uncertainty=Uncertainty("null result"),
        )
        assert ev.uncertainty is not None
