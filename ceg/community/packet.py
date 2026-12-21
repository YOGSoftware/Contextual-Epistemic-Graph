"""The public, data-only submission format. No identity or policy inputs."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, fields
from pathlib import Path

MAX_BYTES = 32768


def text(value: str) -> str:
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > 500
        or value.strip() != value
        or not value.isprintable()
    ):
        raise ValueError("Expected 1–500 printable characters without outer whitespace")
    return value


def slug(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch("[a-z][a-z0-9-]{0,47}", value):
        raise ValueError("Expected a lowercase identifier, up to 48 characters")
    return value


def normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def origin(value: str) -> str:
    """Catch simple DOI aliases. A different label cannot establish independence."""
    label = re.sub(
        r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", normalize(text(value))
    )
    if not label.strip("/"):
        raise ValueError("Missing source identifier")
    return label.rstrip("/")


def _unique(pairs: list[tuple[str, str]]) -> dict[str, str]:
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate field in contribution")
    return dict(pairs)


@dataclass(frozen=True)
class Packet:
    topic: str
    kind: str
    subject: str
    predicate: str
    object: str
    context: str
    source: str
    observation: str
    direction: str
    limitations: str
    model: str

    def __post_init__(self) -> None:
        for key, value in asdict(self).items():
            if key != "model" or value != "":
                text(value)
        slug(self.topic)
        origin(self.source)
        if self.kind not in ("discovery", "replication", "correction", "explanation"):
            raise ValueError("Unknown contribution kind")
        if self.direction not in ("support", "weaken", "neutral"):
            raise ValueError("Unknown evidence direction")

    @classmethod
    def read(cls, path: str | Path) -> Packet:
        with Path(path).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Contribution exceeds 32 KiB")
        try:
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        except RecursionError as exc:
            raise ValueError("Expected a flat contribution") from exc
        if not isinstance(data, dict) or set(data) != {f.name for f in fields(cls)}:
            raise ValueError("Provide exactly the fields in the workshop template")
        return cls(**data)

    @property
    def case(self) -> str:
        # Rephrasing the interpretation, changing topic, account or model, or
        # changing attribution cannot recycle the same reported observation.
        key = json.dumps([origin(self.source), normalize(self.observation)])
        return "case-" + hashlib.sha256(key.encode()).hexdigest()[:24]
