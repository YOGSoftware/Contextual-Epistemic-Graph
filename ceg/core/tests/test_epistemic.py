from datetime import datetime, timezone

import pytest

from core import (
    Acceptability,
    ArgumentState,
    CategoricalState,
    EpistemicKind,
    Id,
    IdKind,
    IntervalState,
    MalformedInputError,
    MissingProvenanceError,
    ProbabilisticState,
    ProvenanceRef,
    TruthValue,
    UnresolvedState,
    Version,
)

T = datetime(2026, 1, 1, tzinfo=timezone.utc)
TARGET = Id(IdKind.CLAIM, "c1")
PROV = ProvenanceRef(Id(IdKind.PROVENANCE, "prov-1"))
V = Version(1, 0, 0)


def cat(value=TruthValue.TRUE):
    return CategoricalState(
        target=TARGET,
        method="bench",
        version=V,
        provenance=PROV,
        timestamp=T,
        value=value,
    )


class TestCategorical:
    def test_true_state(self):
        s = cat(TruthValue.TRUE)
        assert s.kind is EpistemicKind.CATEGORICAL
        assert s.inputs is TARGET
        assert s.method == "bench"
        assert s.version == V
        assert s.provenance == PROV
        assert s.timestamp == T

    def test_unknown_is_a_valid_categorical_value(self):
        # "unknown is valid": UNKNOWN is a first-class truth value
        s = cat(TruthValue.UNKNOWN)
        assert s.value is TruthValue.UNKNOWN

    def test_invalid_value_rejected(self):
        with pytest.raises(MalformedInputError):
            cat(value="true")

    def test_missing_provenance_rejected(self):
        with pytest.raises(MissingProvenanceError):
            CategoricalState(
                target=TARGET,
                method="bench",
                version=V,
                provenance=None,
                timestamp=T,
                value=TruthValue.TRUE,
            )

    def test_wrong_typed_provenance_rejected(self):
        # a bare Id or string is not a provenance reference
        with pytest.raises(MalformedInputError):
            CategoricalState(
                target=TARGET,
                method="bench",
                version=V,
                provenance="prov-1",
                timestamp=T,
                value=TruthValue.TRUE,
            )

    def test_wrong_typed_version_rejected(self):
        # a non-Version version must be a typed failure
        with pytest.raises(MalformedInputError):
            CategoricalState(
                target=TARGET,
                method="bench",
                version="1.0.0",
                provenance=PROV,
                timestamp=T,
                value=TruthValue.TRUE,
            )

    def test_wrong_typed_timestamp_rejected(self):
        # the audit envelope must carry a real timestamp
        with pytest.raises(MalformedInputError):
            CategoricalState(
                target=TARGET,
                method="bench",
                version=V,
                provenance=PROV,
                timestamp="2026-01-01",
                value=TruthValue.TRUE,
            )

    def test_invalid_target_rejected(self):
        with pytest.raises(MalformedInputError):
            CategoricalState(
                target="c1",
                method="bench",
                version=V,
                provenance=PROV,
                timestamp=T,
                value=TruthValue.TRUE,
            )

    def test_equality(self):
        assert cat() == cat()
        assert cat() != cat(TruthValue.FALSE)


class TestProbabilistic:
    def test_bounded_probability(self):
        s = ProbabilisticState(
            target=TARGET,
            method="m",
            version=V,
            provenance=PROV,
            timestamp=T,
            probability=0.5,
        )
        assert s.kind is EpistemicKind.PROBABILISTIC
        assert s.probability == 0.5

    def test_endpoints_valid(self):
        ProbabilisticState(
            target=TARGET,
            method="m",
            version=V,
            provenance=PROV,
            timestamp=T,
            probability=0.0,
        )
        ProbabilisticState(
            target=TARGET,
            method="m",
            version=V,
            provenance=PROV,
            timestamp=T,
            probability=1.0,
        )

    def test_out_of_range_rejected(self):
        for p in (-0.01, 1.01):
            with pytest.raises(MalformedInputError):
                ProbabilisticState(
                    target=TARGET,
                    method="m",
                    version=V,
                    provenance=PROV,
                    timestamp=T,
                    probability=p,
                )

    def test_nan_and_inf_rejected(self):
        # adversarial non-finite input is a typed failure
        for p in (float("nan"), float("inf"), float("-inf")):
            with pytest.raises(MalformedInputError):
                ProbabilisticState(
                    target=TARGET,
                    method="m",
                    version=V,
                    provenance=PROV,
                    timestamp=T,
                    probability=p,
                )

    def test_non_float_rejected(self):
        with pytest.raises(MalformedInputError):
            ProbabilisticState(
                target=TARGET,
                method="m",
                version=V,
                provenance=PROV,
                timestamp=T,
                probability="0.5",
            )

    def test_probability_is_belief_not_truth(self):
        # a probability is an optional belief; it never becomes a truth verdict
        s = ProbabilisticState(
            target=TARGET,
            method="m",
            version=V,
            provenance=PROV,
            timestamp=T,
            probability=0.9,
        )
        assert s.probability == 0.9
        assert not isinstance(s, CategoricalState)


class TestInterval:
    def test_valid_interval(self):
        s = IntervalState(
            target=TARGET,
            method="m",
            version=V,
            provenance=PROV,
            timestamp=T,
            lower=0.2,
            upper=0.6,
        )
        assert s.kind is EpistemicKind.INTERVAL
        assert (s.lower, s.upper) == (0.2, 0.6)

    def test_point_interval_valid(self):
        IntervalState(
            target=TARGET,
            method="m",
            version=V,
            provenance=PROV,
            timestamp=T,
            lower=0.5,
            upper=0.5,
        )

    def test_inverted_interval_rejected(self):
        with pytest.raises(MalformedInputError):
            IntervalState(
                target=TARGET,
                method="m",
                version=V,
                provenance=PROV,
                timestamp=T,
                lower=0.7,
                upper=0.2,
            )

    def test_out_of_bounds_rejected(self):
        with pytest.raises(MalformedInputError):
            IntervalState(
                target=TARGET,
                method="m",
                version=V,
                provenance=PROV,
                timestamp=T,
                lower=-0.1,
                upper=1.0,
            )
        with pytest.raises(MalformedInputError):
            IntervalState(
                target=TARGET,
                method="m",
                version=V,
                provenance=PROV,
                timestamp=T,
                lower=0.0,
                upper=1.1,
            )

    def test_non_finite_rejected(self):
        with pytest.raises(MalformedInputError):
            IntervalState(
                target=TARGET,
                method="m",
                version=V,
                provenance=PROV,
                timestamp=T,
                lower=float("nan"),
                upper=0.5,
            )


class TestArgument:
    def test_acceptable(self):
        s = ArgumentState(
            target=TARGET,
            method="dung",
            version=V,
            provenance=PROV,
            timestamp=T,
            acceptability=Acceptability.ACCEPTABLE,
        )
        assert s.kind is EpistemicKind.ARGUMENT_BASED
        assert s.acceptability is Acceptability.ACCEPTABLE

    def test_undecided_is_valid(self):
        s = ArgumentState(
            target=TARGET,
            method="dung",
            version=V,
            provenance=PROV,
            timestamp=T,
            acceptability=Acceptability.UNDECIDED,
        )
        assert s.acceptability is Acceptability.UNDECIDED

    def test_invalid_acceptability_rejected(self):
        with pytest.raises(MalformedInputError):
            ArgumentState(
                target=TARGET,
                method="dung",
                version=V,
                provenance=PROV,
                timestamp=T,
                acceptability="acceptable",
            )


class TestUnresolved:
    def test_unresolved_is_a_valid_result(self):
        # abstention is a first-class epistemic state, not an error
        s = UnresolvedState(
            target=TARGET,
            method="m",
            version=V,
            provenance=PROV,
            timestamp=T,
            reason="missing context",
        )
        assert s.kind is EpistemicKind.UNRESOLVED
        assert s.reason == "missing context"

    def test_empty_reason_rejected(self):
        with pytest.raises(MalformedInputError):
            UnresolvedState(
                target=TARGET,
                method="m",
                version=V,
                provenance=PROV,
                timestamp=T,
                reason="",
            )


class TestBaseIsAbstract:
    def test_base_kind_raises(self):
        # EpistemicState is a base; concrete states come from subclasses
        from core import EpistemicState

        base = EpistemicState(
            target=TARGET, method="m", version=V, provenance=PROV, timestamp=T
        )
        with pytest.raises(NotImplementedError):
            _ = base.kind
