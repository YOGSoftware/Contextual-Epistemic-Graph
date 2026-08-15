import pytest

from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    Version,
    Versioned,
)


def prov():
    return ProvenanceRef(Id(IdKind.PROVENANCE, "prov-1"))


class TestVersion:
    def test_defaults(self):
        v = Version(1)
        assert (v.major, v.minor, v.patch) == (1, 0, 0)

    def test_equality_by_components(self):
        assert Version(1, 0, 0) == Version(1, 0, 0)
        assert Version(1, 0, 0) != Version(1, 0, 1)

    def test_ordering(self):
        assert Version(1, 0, 0) < Version(1, 0, 1) < Version(1, 1, 0) < Version(2, 0, 0)
        assert Version(2, 0, 0) > Version(1, 9, 9)
        assert sorted([Version(2, 0, 0), Version(1, 0, 0), Version(1, 1, 0)]) == [
            Version(1, 0, 0),
            Version(1, 1, 0),
            Version(2, 0, 0),
        ]

    def test_prerelease_does_not_change_ordering(self):
        # ordering is by (major, minor, patch) only
        assert Version(1, 0, 0, "rc1") == Version(1, 0, 0)

    def test_str(self):
        assert str(Version(1, 2, 3)) == "1.2.3"
        assert str(Version(1, 2, 3, "rc1")) == "1.2.3-rc1"

    def test_hashable(self):
        assert hash(Version(1, 0, 0)) == hash(Version(1, 0, 0))


class TestVersionValidation:
    def test_negative_component_rejected(self):
        with pytest.raises(MalformedInputError):
            Version(-1, 0, 0)
        with pytest.raises(MalformedInputError):
            Version(0, -1, 0)

    def test_non_int_component_rejected(self):
        with pytest.raises(MalformedInputError):
            Version("1", 0, 0)

    def test_bool_component_rejected(self):
        # bool is a subclass of int; treat it as adversarial input
        with pytest.raises(MalformedInputError):
            Version(True, 0, 0)

    def test_bad_prerelease_rejected(self):
        with pytest.raises(MalformedInputError):
            Version(1, 0, 0, prerelease=123)

    def test_empty_prerelease_rejected(self):
        with pytest.raises(MalformedInputError):
            Version(1, 0, 0, prerelease="")


class TestVersioned:
    def test_wraps_value(self):
        v = Versioned(
            value=Id(IdKind.CLAIM, "c1"), version=Version(1, 0, 0), provenance=prov()
        )
        assert v.value.kind is IdKind.CLAIM
        assert v.version == Version(1, 0, 0)
        assert v.provenance.record.value == "prov-1"
        assert v.timestamp is not None

    def test_missing_version_rejected(self):
        with pytest.raises(MalformedInputError):
            Versioned(value="x", version=None, provenance=prov())

    def test_missing_provenance_is_typed_failure(self):
        # a versioned result without provenance is incomplete
        with pytest.raises(MissingProvenanceError):
            Versioned(value="x", version=Version(1, 0, 0), provenance=None)

    def test_wrong_typed_version_rejected(self):
        # a non-Version version must not slip into an auditable result
        with pytest.raises(MalformedInputError):
            Versioned(value="x", version="1.0.0", provenance=prov())

    def test_wrong_typed_provenance_rejected(self):
        # a non-ProvenanceRef provenance must be a typed failure
        with pytest.raises(MalformedInputError):
            Versioned(value="x", version=Version(1, 0, 0), provenance="prov-1")

    def test_wrong_typed_timestamp_rejected(self):
        with pytest.raises(MalformedInputError):
            Versioned(
                value="x",
                version=Version(1, 0, 0),
                provenance=prov(),
                timestamp="2026-01-01",  # type: ignore[arg-type]
            )
