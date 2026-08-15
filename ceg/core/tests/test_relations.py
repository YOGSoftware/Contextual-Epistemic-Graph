import pytest

from core import Id, IdKind, MalformedInputError, ProvenanceRef, RelationKind


class TestRelationKind:
    def test_canonical_classifications_present(self):
        # every EXAMPLES.md allowed classification is a stable RelationKind
        expected = {
            "duplicates",
            "paraphrase",
            "lemma",
            "novel_claim",
            "new_proof",
            "refinement",
            "new_context",
            "contradiction",
            "context_mismatch",
            "approximates",
            "compatible",
            "competing",
            "unresolved",
            "underspecified",
            "attributed",
            "quarantined",
        }
        values = {r.value for r in RelationKind}
        assert expected <= values

    def test_abstention_kinds_are_valid(self):
        # unknown/underspecified are legitimate classifications, not errors
        assert RelationKind.UNRESOLVED in RelationKind
        assert RelationKind.UNDERSPECIFIED in RelationKind
        assert RelationKind.UNRESOLVED.value == "unresolved"

    def test_enum_members_are_stable_and_hashable(self):
        assert RelationKind.DUPLICATES is RelationKind.DUPLICATES
        assert hash(RelationKind.CONTRADICTION) == hash(RelationKind.CONTRADICTION)
        # distinct kinds are distinct
        assert RelationKind.CONTRADICTION != RelationKind.CONTEXT_MISMATCH


class TestProvenanceRef:
    def test_valid_reference(self):
        r = ProvenanceRef(Id(IdKind.PROVENANCE, "prov-1"))
        assert r.record.value == "prov-1"
        assert str(r) == "provenance:prov-1"

    def test_equality(self):
        a = ProvenanceRef(Id(IdKind.PROVENANCE, "prov-1"))
        b = ProvenanceRef(Id(IdKind.PROVENANCE, "prov-1"))
        c = ProvenanceRef(Id(IdKind.PROVENANCE, "prov-2"))
        assert a == b
        assert a != c

    def test_must_reference_provenance_kind(self):
        # a provenance ref to a non-provenance Id is malformed
        with pytest.raises(MalformedInputError):
            ProvenanceRef(Id(IdKind.CLAIM, "c1"))

    def test_must_be_an_id(self):
        with pytest.raises(MalformedInputError):
            ProvenanceRef("prov-1")
