from core import (
    AdversarialInputError,
    AmbiguityError,
    CoreError,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    StaleVersionError,
    UnsupportedSemanticsError,
)

ERRORS = [
    MalformedInputError,
    AmbiguityError,
    MissingProvenanceError,
    UnsupportedSemanticsError,
    StaleVersionError,
    AdversarialInputError,
    ResourceLimitError,
]


class TestErrorHierarchy:
    def test_all_failure_modes_are_core_errors(self):
        # each documented failure mode maps to a typed CoreError subclass
        for err in ERRORS:
            assert issubclass(err, CoreError)

    def test_errors_are_exceptions(self):
        assert issubclass(CoreError, Exception)

    def test_each_error_is_distinct_and_constructible(self):
        for err in ERRORS:
            e = err("message")
            assert isinstance(e, CoreError)
            assert str(e) == "message"

    def test_abstention_is_not_an_error(self):
        # unresolved epistemic state is a result, not an exception
        from core import UnresolvedState

        assert not issubclass(UnresolvedState, CoreError)
