from dataclasses import FrozenInstanceError

import pytest

from core import (
    CoreError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
)


def make_id(kind=IdKind.CLAIM, value="c1"):
    return Id(kind=kind, value=value)


class TestIdConstruction:
    def test_valid_id(self):
        i = make_id()
        assert i.kind is IdKind.CLAIM
        assert i.value == "c1"
        assert str(i) == "claim:c1"

    def test_all_kinds_constructible(self):
        for kind in IdKind:
            i = Id(kind=kind, value="x")
            assert i.kind is kind

    def test_equality_and_hash(self):
        a = make_id(value="abc")
        b = make_id(value="abc")
        c = make_id(value="abd")
        assert a == b
        assert hash(a) == hash(b)
        assert a != c
        # same value, different kind -> different identity
        assert Id(IdKind.EVIDENCE, "abc") != a

    def test_immutable(self):
        i = make_id()
        with pytest.raises(FrozenInstanceError):
            i.value = "changed"  # frozen dataclass rejects mutation


class TestIdValidation:
    def test_empty_value_rejected(self):
        with pytest.raises(MalformedInputError):
            make_id(value="")

    def test_non_string_value_rejected(self):
        with pytest.raises(MalformedInputError):
            make_id(value=123)

    def test_non_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            Id(kind="claim", value="x")

    def test_control_characters_rejected(self):
        # NUL and other control chars in external input are malformed
        for bad in ("a\x00b", "a\nb", "\x7f"):
            with pytest.raises(MalformedInputError):
                make_id(value=bad)

    def test_c1_and_unicode_separator_rejected(self):
        # C1 controls (0x80-0x9F) and unicode line/paragraph separators are hostile
        for bad in ("a\x80b", "a\u2028b", "a\u2029b"):
            with pytest.raises(MalformedInputError):
                make_id(value=bad)

    def test_non_ascii_text_allowed(self):
        # ordinary unicode text is a legitimate identifier value
        i = Id(IdKind.CLAIM, "地球 orbits 太阳")
        assert i.value == "地球 orbits 太阳"

    def test_overlong_value_is_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            make_id(value="x" * 2048)

    def test_overlong_is_a_core_error(self):
        # resource-limit is part of the typed failure hierarchy
        with pytest.raises(CoreError):
            make_id(value="x" * 2048)


class TestIdSecurity:
    def test_hostile_input_is_typed_failure(self):
        # adversarial data must produce a typed failure, never silently accepted
        with pytest.raises((MalformedInputError, ResourceLimitError)):
            Id(IdKind.CLAIM, "x\x00".join("payload"))

    def test_injection_strings_are_just_values(self):
        # untrusted text is treated as a value, never executed
        i = Id(IdKind.CLAIM, "__import__('os').system('x')")
        assert i.value == "__import__('os').system('x')"
