"""Model store port.

The models module defines ports and semantic records only; concrete
persistence/storage adapters are owned by the `storage` module. A
:class:`ModelStore` is the abstract append-only model interface: commands
append immutable records, queries return immutable results. A point lookup of
an unrecorded id returns ``None`` (abstention: "unknown is valid"); derived
index queries return reproducible projections over the appended records.
"""

from typing import Protocol

from core import Id

from .model import Model
from .theory import Theory

__all__ = ["ModelStore"]


class ModelStore(Protocol):
    """Append-only model port.

    Implementations must reject overwriting or deleting an immutable record by
    id (append/version oriented), return ``None`` for absent point lookups, and
    keep derived index results reproducible from the appended records.
    """

    def append_model(self, model: Model) -> Model: ...

    def append_theory(self, theory: Theory) -> Theory: ...

    def model(self, id: Id) -> Model | None: ...

    def theory(self, id: Id) -> Theory | None: ...

    def models(self) -> tuple[Model, ...]: ...

    def theories(self) -> tuple[Theory, ...]: ...
