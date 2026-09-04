"""Actionable errors for the researcher-facing CEG workbench."""

from __future__ import annotations

from core import CoreError, Id, Version

__all__ = [
    "ClaimContextMissingError",
    "ClaimNotFoundError",
    "DatasetFormatError",
    "ResearchInputError",
    "StaleClaimRevisionError",
    "WorkbenchClosedError",
]


class ResearchInputError(CoreError):
    """Researcher input is invalid and includes a corrective action."""


class ClaimNotFoundError(CoreError):
    """A requested claim identity is not present in this workbench."""

    def __init__(self, claim: Id | str) -> None:
        super().__init__(
            f"Claim {claim!s} is not present in this CEG workbench. "
            "Use claims() to list available claims or submit_claim() to create it."
        )


class ClaimContextMissingError(CoreError):
    """A context-aware operation was requested for a context-free claim."""

    def __init__(self, claim: Id) -> None:
        super().__init__(
            f"Claim {claim} requires a context for this operation. "
            "Attach one with add_context(), including explicit unknown values "
            "when a dimension is genuinely unresolved."
        )


class StaleClaimRevisionError(CoreError):
    """A mutation attempted to build on a non-latest immutable revision."""

    def __init__(self, claim: Id, supplied: Version, latest: Version) -> None:
        super().__init__(
            f"Claim {claim} revision {supplied} is stale; latest is {latest}. "
            "Call get_claim() and retry against the latest immutable revision."
        )


class DatasetFormatError(CoreError):
    """A research dataset does not satisfy the documented demo schema."""


class WorkbenchClosedError(CoreError):
    """An operation was attempted after the workbench was closed."""

    def __init__(self) -> None:
        super().__init__(
            "This CEG workbench is closed. Create a new CEG instance before "
            "performing another operation."
        )
