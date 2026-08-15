"""Behavior and invariants for evidence assessment."""

import pytest
from conftest import (
    activity,
    claim,
    evidence_id,
    link,
    observation,
    prov,
    result,
    source,
)
from core import IdKind, MalformedInputError, ResourceLimitError, Version

from evidence import (
    Evidence,
    EvidenceActivity,
    EvidenceAssessment,
    EvidenceBearing,
    EvidenceDirection,
    Uncertainty,
    assess_evidence,
)


def make_activity(id, provenance, method="ceg.evidence.bearing"):
    return EvidenceActivity(
        id=id,
        version=Version(1, 0, 0),
        provenance=provenance,
        method=method,
    )


def make_evidence(direction=None):
    eid = evidence_id("e1")
    return Evidence(
        id=eid,
        version=Version(1, 0, 0),
        provenance=prov("ev-p"),
        observation=observation("o1"),
        observation_version=Version(1),
        claim=claim("c1"),
        link=link(eid, source("s1")),
        label="evidence item",
        direction=direction,
    )


class TestEvidenceActivity:
    def test_valid(self):
        act = make_activity(activity("a1"), prov("a-p"))
        assert act.id.kind is IdKind.ACTIVITY
        assert act.method == "ceg.evidence.bearing"

    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            make_activity(claim("c1"), prov("a-p"))

    def test_empty_method_rejected(self):
        with pytest.raises(MalformedInputError):
            make_activity(activity("a2"), prov("a-p"), method="")

    def test_oversized_method_rejected(self):
        with pytest.raises(ResourceLimitError):
            make_activity(activity("a3"), prov("a-p"), method="x" * 257)


class TestEvidenceAssessment:
    def test_support_bearing(self):
        ev = make_evidence(direction=EvidenceDirection.SUPPORT)
        act = make_activity(activity("a1"), prov("a-p"))
        res = assess_evidence(ev, act)
        assert res.id.kind is IdKind.RESULT
        assert res.evidence == ev.id
        assert res.claim == ev.claim
        assert res.bearing is EvidenceBearing.SUPPORT
        assert res.activity == act.id
        assert res.method == act.method
        assert res.uncertainty is None

    def test_weaken_and_neutral_map(self):
        ev = make_evidence(direction=EvidenceDirection.WEAKEN)
        res = assess_evidence(ev, make_activity(activity("a1"), prov("a-p")))
        assert res.bearing is EvidenceBearing.WEAKEN
        ev2 = make_evidence(direction=EvidenceDirection.NEUTRAL)
        res2 = assess_evidence(ev2, make_activity(activity("a1"), prov("a-p")))
        assert res2.bearing is EvidenceBearing.NEUTRAL

    def test_no_direction_abstains_unknown(self):
        ev = make_evidence(direction=None)
        res = assess_evidence(ev, make_activity(activity("a1"), prov("a-p")))
        assert res.bearing is EvidenceBearing.UNKNOWN
        assert res.uncertainty is not None
        assert res.uncertainty.reason != ""

    def test_result_identity_binds_activity_and_evidence(self):
        act = make_activity(activity("a1"), prov("a-p"))
        res1 = assess_evidence(make_evidence(), act)
        res2 = assess_evidence(make_evidence(), act)
        assert res1.id == res2.id  # deterministic over immutable inputs

    def test_result_identity_binds_evidence_version(self):
        ev = make_evidence()
        # same evidence, a distinct assessment activity
        res1 = assess_evidence(ev, make_activity(activity("a1"), prov("a-p")))
        res2 = assess_evidence(ev, make_activity(activity("a2"), prov("a-p2")))
        assert res1.id != res2.id

    def test_result_exposes_evidence_version_and_binds_activity_version(self):
        ev = make_evidence()
        first_activity = make_activity(activity("a1"), prov("a-p"))
        revised_activity = EvidenceActivity(
            id=first_activity.id,
            version=Version(2),
            provenance=first_activity.provenance,
            method="ceg.evidence.bearing-v2",
        )
        first = assess_evidence(ev, first_activity)
        revised = assess_evidence(ev, revised_activity)
        assert first.evidence_version == ev.version
        assert first.id != revised.id

    def test_wrong_argument_types_rejected(self):
        act = make_activity(activity("a1"), prov("a-p"))
        with pytest.raises(MalformedInputError):
            assess_evidence("not-evidence", act)  # type: ignore[arg-type]
        with pytest.raises(MalformedInputError):
            assess_evidence(make_evidence(), "not-activity")  # type: ignore[arg-type]

    def test_shared_provenance_rejected(self):
        ev = make_evidence()
        act = make_activity(activity("a1"), prov("ev-p"))  # same provenance ref
        with pytest.raises(MalformedInputError):
            assess_evidence(ev, act)


class TestAssessmentValueInvariants:
    def test_assessment_requires_result_kind(self):
        with pytest.raises(MalformedInputError):
            EvidenceAssessment(
                id=claim("c1"),
                version=Version(1, 0, 0),
                provenance=prov("a-p"),
                evidence=evidence_id("e1"),
                evidence_version=Version(1, 0, 0),
                claim=claim("c1"),
                bearing=EvidenceBearing.SUPPORT,
                activity=activity("a1"),
                method="ceg.evidence.bearing",
            )

    def test_assessment_requires_evidence_and_claim_kinds(self):
        with pytest.raises(MalformedInputError):
            EvidenceAssessment(
                id=result("r1"),
                version=Version(1, 0, 0),
                provenance=prov("a-p"),
                evidence=claim("c1"),
                evidence_version=Version(1, 0, 0),
                claim=claim("c1"),
                bearing=EvidenceBearing.SUPPORT,
                activity=activity("a1"),
                method="m",
            )
        with pytest.raises(MalformedInputError):
            EvidenceAssessment(
                id=result("r2"),
                version=Version(1, 0, 0),
                provenance=prov("a-p"),
                evidence=evidence_id("e1"),
                evidence_version=Version(1, 0, 0),
                claim=evidence_id("e1"),
                bearing=EvidenceBearing.SUPPORT,
                activity=activity("a1"),
                method="m",
            )

    def test_assessment_requires_activity_kind_and_bearing(self):
        with pytest.raises(MalformedInputError):
            EvidenceAssessment(
                id=result("r3"),
                version=Version(1, 0, 0),
                provenance=prov("a-p"),
                evidence=evidence_id("e1"),
                evidence_version=Version(1, 0, 0),
                claim=claim("c1"),
                bearing=EvidenceBearing.SUPPORT,
                activity=claim("c1"),
                method="m",
            )

    def test_unknown_bearing_is_a_valid_value(self):
        res = EvidenceAssessment(
            id=result("r4"),
            version=Version(1, 0, 0),
            provenance=prov("a-p"),
            evidence=evidence_id("e1"),
            evidence_version=Version(1, 0, 0),
            claim=claim("c1"),
            bearing=EvidenceBearing.UNKNOWN,
            activity=activity("a1"),
            method="m",
            uncertainty=Uncertainty("no direction"),
        )
        assert res.bearing is EvidenceBearing.UNKNOWN
