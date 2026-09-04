"""Researcher-facing entry point for the Contextual Epistemic Graph project.

Advanced users can continue importing the bounded lower-level packages such as
``context``, ``evidence``, ``graph``, and ``retrieval`` directly.
"""

from .dataset import DatasetSummary, load_dataset
from .errors import (
    ClaimContextMissingError,
    ClaimNotFoundError,
    DatasetFormatError,
    ResearchInputError,
    StaleClaimRevisionError,
    WorkbenchClosedError,
)
from .workbench import (
    CEG,
    AnalysisStatus,
    ClaimAnalysis,
    ClaimRef,
    EvidenceBundle,
    ProvenanceTrail,
    ResearchClaim,
    SearchResult,
)

__all__ = [
    "CEG",
    "AnalysisStatus",
    "ClaimAnalysis",
    "ClaimContextMissingError",
    "ClaimNotFoundError",
    "ClaimRef",
    "DatasetFormatError",
    "DatasetSummary",
    "EvidenceBundle",
    "ProvenanceTrail",
    "ResearchClaim",
    "ResearchInputError",
    "SearchResult",
    "StaleClaimRevisionError",
    "WorkbenchClosedError",
    "load_dataset",
]
