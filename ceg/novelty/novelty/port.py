"""Technology-neutral append-oriented persistence port for novelty results."""

from __future__ import annotations

from typing import Protocol

from core import Id, Version

from .classify import NoveltyAssessment

__all__ = ["NoveltyAssessmentRepository"]


class NoveltyAssessmentRepository(Protocol):
    """Port implemented by storage adapters without coupling novelty to storage."""

    def append(self, assessment: NoveltyAssessment) -> None:
        """Append one immutable assessment or fail on conflicting replay."""

    def get_exact(self, assessment: Id, version: Version) -> NoveltyAssessment | None:
        """Return one exact assessment revision; ``None`` means not recorded."""

    def history(self, assessment: Id) -> tuple[NoveltyAssessment, ...]:
        """Return immutable revisions in ascending version order."""
