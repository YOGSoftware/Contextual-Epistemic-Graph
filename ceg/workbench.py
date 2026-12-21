"""Thin researcher-facing composition API over implemented CEG modules.

The workbench coordinates existing public contracts. It does not replace their
domain types or infer truth from retrieval, evidence counts, or consensus.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import InitVar, dataclass, field, replace
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, cast

from context import (
    ComparisonActivity,
    CompatibilityResult,
    Context,
    Definition,
    Dimension,
    compare_contexts,
)
from core import Id, IdKind, MalformedInputError, ProvenanceRef, Version
from evidence import Evidence, EvidenceDirection, Observation, SourceLink
from graph import Edge, Graph, Node
from ontology import (
    Property,
    PropertyKind,
    PropertyStatus,
    Term,
    TermKind,
    TermStatus,
)
from provenance import InMemoryLineageStore, ProvenanceAnchor, ProvenanceEntity
from retrieval import Query, Ranking, RetrievalActivity, retrieve
from storage import (
    CodecRegistry,
    ExplicitDomainJsonCodec,
    InMemoryRepositoryAdapter,
    Principal,
    Record,
    RepositoryAdapter,
    RoleAuthorizationPolicy,
    SQLiteRepositoryAdapter,
    StorageAction,
)
from symbolic import (
    EntailmentResult,
    EntailmentStatus,
    Literal,
    LogicKind,
    LogicProfile,
    Rule,
    SymbolicActivity,
    TheoryInput,
    infer,
)

from .errors import (
    ClaimContextMissingError,
    ClaimNotFoundError,
    ResearchInputError,
    StaleClaimRevisionError,
    WorkbenchClosedError,
)

if TYPE_CHECKING:
    from .dataset import DatasetSummary

__all__ = [
    "CEG",
    "AnalysisStatus",
    "ClaimAnalysis",
    "ClaimRef",
    "EvidenceBundle",
    "ProvenanceTrail",
    "ResearchClaim",
    "SearchResult",
]

MAX_TEXT_LENGTH = 1_024
MAX_ITEMS = 1_000
_TOKENS = re.compile(r"[A-Za-z0-9]+")


def _text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ResearchInputError(
            f"{name} must be non-empty text. Supply a meaningful value rather "
            "than an empty placeholder."
        )
    if len(value) > MAX_TEXT_LENGTH:
        raise ResearchInputError(
            f"{name} exceeds {MAX_TEXT_LENGTH} characters. Store large artifacts "
            "separately and use a bounded label or identifier here."
        )
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ResearchInputError(
            f"{name} contains control characters. Remove them and retry."
        )
    return value.strip()


def _next_version(version: Version) -> Version:
    return Version(version.major, version.minor, version.patch + 1)


def _slug(value: str) -> str:
    result = "-".join(token.lower() for token in _TOKENS.findall(value))
    return result[:96] or "item"


class AnalysisStatus(Enum):
    """Conservative user-facing state for a claim inspection."""

    ESTABLISHED = "established"
    CONDITIONAL = "conditional"
    APPROXIMATE = "approximate"
    CONTESTED = "contested"
    UNDERSPECIFIED = "underspecified"
    UNVERIFIED = "unverified"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ClaimRef:
    """An exact immutable claim revision reference."""

    id: Id
    version: Version

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id) or self.id.kind is not IdKind.CLAIM:
            raise MalformedInputError("ClaimRef.id must be a CLAIM-kind Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("ClaimRef.version must be a Version")

    def __str__(self) -> str:
        return f"{self.id}@{self.version}"


@dataclass(frozen=True)
class EvidenceBundle:
    """The exact observation and evidence revision recorded together."""

    observation: Observation
    evidence: Evidence
    source_label: str

    def __post_init__(self) -> None:
        _text(self.source_label, "source_label")
        if self.evidence.observation != self.observation.id:
            raise MalformedInputError(
                "EvidenceBundle evidence must reference its observation"
            )
        if self.evidence.observation_version != self.observation.version:
            raise MalformedInputError(
                "EvidenceBundle must preserve the exact observation revision"
            )

    def __str__(self) -> str:
        direction = (
            self.evidence.direction.value if self.evidence.direction else "unknown"
        )
        return f"{self.evidence.id}@{self.evidence.version} ({direction})"


@dataclass(frozen=True)
class ResearchClaim:
    """Facade-owned workflow record around a canonical CLAIM identity.

    Lower-level modules currently share claim identity but do not own one
    canonical claim-content object. This immutable record is therefore an
    application composition value, not a replacement lower-level domain type.
    """

    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime
    subject: str
    predicate: str
    object: str
    subject_entity: Id | None = None
    object_entity: Id | None = None
    context: Context | None = None
    evidence: tuple[EvidenceBundle, ...] = ()
    dependencies: tuple[ClaimRef, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id) or self.id.kind is not IdKind.CLAIM:
            raise MalformedInputError("ResearchClaim.id must be a CLAIM-kind Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("ResearchClaim.version must be a Version")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                "ResearchClaim.provenance must be a ProvenanceRef"
            )
        if not isinstance(
            self.timestamp, datetime
        ) or self.timestamp.utcoffset() != timedelta(0):
            raise MalformedInputError("ResearchClaim.timestamp must be aware UTC")
        _text(self.subject, "subject")
        _text(self.predicate, "predicate")
        _text(self.object, "object")
        for name in ("subject_entity", "object_entity"):
            value = getattr(self, name)
            if value is not None and (
                not isinstance(value, Id) or value.kind is not IdKind.ENTITY
            ):
                raise MalformedInputError(
                    f"ResearchClaim.{name} must be an ENTITY-kind Id or None"
                )
        if self.context is not None and not isinstance(self.context, Context):
            raise MalformedInputError("ResearchClaim.context must be Context or None")
        if not isinstance(self.evidence, tuple) or not all(
            isinstance(item, EvidenceBundle) for item in self.evidence
        ):
            raise MalformedInputError(
                "ResearchClaim.evidence must be a tuple of EvidenceBundle"
            )
        if not isinstance(self.dependencies, tuple) or not all(
            isinstance(item, ClaimRef) for item in self.dependencies
        ):
            raise MalformedInputError(
                "ResearchClaim.dependencies must be a tuple of ClaimRef"
            )
        if len(self.evidence) > MAX_ITEMS or len(self.dependencies) > MAX_ITEMS:
            raise ResearchInputError(
                f"A claim may contain at most {MAX_ITEMS} evidence items or dependencies."
            )
        if len({item.evidence.id for item in self.evidence}) != len(self.evidence):
            raise MalformedInputError(
                "ResearchClaim evidence identities must be unique"
            )
        if len({item.id for item in self.dependencies}) != len(self.dependencies):
            raise MalformedInputError("ResearchClaim dependencies must be unique")

    @property
    def statement(self) -> str:
        return f"{self.subject} {self.predicate} {self.object}"

    @property
    def ref(self) -> ClaimRef:
        return ClaimRef(self.id, self.version)

    def __str__(self) -> str:
        return f"{self.id}@{self.version}: {self.statement}"


class _VersionedPayload(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def version(self) -> Version: ...

    @property
    def provenance(self) -> ProvenanceRef: ...

    @property
    def timestamp(self) -> datetime: ...


@dataclass(frozen=True)
class ProvenanceTrail:
    """Resolvable provenance anchors from an object back to its root."""

    anchors: tuple[ProvenanceAnchor, ...]

    def explain(self) -> str:
        if not self.anchors:
            return "No resolvable provenance anchor is available."
        return "\n".join(
            f"{index}. {anchor.id}@{anchor.version}: {anchor.label}"
            for index, anchor in enumerate(self.anchors, start=1)
        )

    def __str__(self) -> str:
        return self.explain()


@dataclass(frozen=True)
class SearchResult:
    """A retrieval ranking paired with the exact recalled claim revisions."""

    query: str
    ranking: Ranking
    claims: tuple[ResearchClaim, ...]

    def explain(self) -> str:
        if not self.claims:
            return (
                f"No lexical candidates matched {self.query!r}. This is retrieval "
                "abstention, not evidence that no related knowledge exists."
            )
        lines = [
            (
                f"Lexical candidates for {self.query!r} "
                f"({len(self.claims)}/{self.ranking.total_matches} shown):"
            )
        ]
        for candidate, claim in zip(self.ranking.candidates, self.claims, strict=True):
            lines.append(
                f"- {claim.id}@{claim.version}: score={candidate.score:.3f}; "
                f"matched={','.join(candidate.matched_terms)}; {claim.statement}"
            )
        lines.append("Retrieval score is lexical overlap, not truth or equivalence.")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.explain()


@dataclass(frozen=True)
class ClaimAnalysis:
    """Deterministic inspection of recorded claim inputs and reasoning output."""

    claim: ResearchClaim
    status: AnalysisStatus
    supporting_evidence: tuple[EvidenceBundle, ...]
    weakening_evidence: tuple[EvidenceBundle, ...]
    neutral_evidence: tuple[EvidenceBundle, ...]
    unstated_evidence: tuple[EvidenceBundle, ...]
    reasoning: EntailmentResult | None
    limitations: tuple[str, ...]

    def explain(self) -> str:
        context_text = (
            ", ".join(
                f"{item.property.label}={item.value}"
                for item in self.claim.context.dimensions
            )
            if self.claim.context is not None
            else "missing"
        )
        lines = [
            f"Claim: {self.claim}",
            f"Status: {self.status.value.upper()}",
            f"Context: {context_text}",
            (
                "Evidence: "
                f"{len(self.supporting_evidence)} supporting, "
                f"{len(self.weakening_evidence)} weakening, "
                f"{len(self.neutral_evidence)} neutral, "
                f"{len(self.unstated_evidence)} unstated"
            ),
            f"Dependencies: {len(self.claim.dependencies)}",
            f"Provenance: {self.claim.provenance.record}",
        ]
        if self.reasoning is not None:
            lines.append(
                f"Reasoning: {self.reasoning.status.value} under "
                f"{self.reasoning.method}; target={self.reasoning.literal.symbol}"
            )
            if self.reasoning.uncertainty:
                lines.append(f"Reasoning limitation: {self.reasoning.uncertainty}")
        lines.append("Limitations:")
        lines.extend(f"- {item}" for item in self.limitations)
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.explain()


def _workbench_codec() -> ExplicitDomainJsonCodec:
    """Return the explicit allowlist for durable workbench records."""

    return ExplicitDomainJsonCodec(
        name="ceg.research-workbench",
        version=1,
        types={
            "analysis_status": AnalysisStatus,
            "claim_ref": ClaimRef,
            "context": Context,
            "context_definition": Definition,
            "context_dimension": Dimension,
            "evidence": Evidence,
            "evidence_bundle": EvidenceBundle,
            "evidence_direction": EvidenceDirection,
            "observation": Observation,
            "ontology_property": Property,
            "ontology_property_kind": PropertyKind,
            "ontology_property_status": PropertyStatus,
            "ontology_term": Term,
            "ontology_term_kind": TermKind,
            "ontology_term_status": TermStatus,
            "provenance_anchor": ProvenanceAnchor,
            "provenance_entity": ProvenanceEntity,
            "research_claim": ResearchClaim,
            "source_link": SourceLink,
        },
    )


@dataclass
class CEG:
    """Local research workbench coordinating CEG's public module contracts.

    Pass ``database=None`` for an in-memory session or a path for durable SQLite
    storage. Writes are immutable revisions and are persisted immediately.
    """

    database: str | Path | None = None
    provenance_label: str = "local-research-session"
    _store: RepositoryAdapter = field(init=False, repr=False)
    _lineage: InMemoryLineageStore = field(init=False, repr=False)
    _claims: dict[Id, list[ResearchClaim]] = field(init=False, repr=False)
    _entities: dict[Id, ProvenanceEntity] = field(init=False, repr=False)
    _properties: dict[str, Property] = field(init=False, repr=False)
    _reasoning: dict[Id, list[EntailmentResult]] = field(init=False, repr=False)
    _root: ProvenanceAnchor = field(init=False, repr=False)
    _counter: int = field(init=False, repr=False, default=0)
    _closed: bool = field(init=False, repr=False, default=False)

    _adapter: InitVar[SQLiteRepositoryAdapter | None] = None

    @staticmethod
    def _open_database(database: str | Path) -> SQLiteRepositoryAdapter:
        policy = RoleAuthorizationPolicy(
            {
                "researcher": frozenset(
                    {
                        StorageAction.READ,
                        StorageAction.APPEND,
                        StorageAction.SNAPSHOT,
                        StorageAction.MIGRATE,
                        StorageAction.ROLLBACK,
                    }
                )
            }
        )
        return SQLiteRepositoryAdapter(
            database,
            principal=Principal("ceg-researcher", ("researcher",)),
            authorization=policy,
            codecs=CodecRegistry(_workbench_codec()),
        )

    @classmethod
    @contextmanager
    def atomic(
        cls, database: str | Path, *, provenance_label: str
    ) -> Iterator[tuple[CEG, SQLiteRepositoryAdapter]]:
        """Load after acquiring the write lock. Discard session state on exit."""
        with cls._open_database(database) as store, store.transaction():
            graph = cls(database, provenance_label, _adapter=store)
            try:
                yield graph, store
            finally:
                graph._closed = True

    def __post_init__(self, _adapter: SQLiteRepositoryAdapter | None) -> None:
        self.provenance_label = _text(self.provenance_label, "provenance_label")
        self._lineage = InMemoryLineageStore()
        self._claims = {}
        self._entities = {}
        self._properties = {}
        self._reasoning = {}
        if _adapter is not None:
            self._store = _adapter
        elif self.database is None:
            self._store = InMemoryRepositoryAdapter()
        else:
            self._store = self._open_database(self.database)
        self._load()

    def __enter__(self) -> CEG:  # noqa: PYI034 -- Python 3.10 has no typing.Self
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        """Close a durable database; repeated calls are harmless."""

        if self._closed:
            return
        if isinstance(self._store, SQLiteRepositoryAdapter):
            self._store.close()
        self._closed = True

    def _require_open(self) -> None:
        if self._closed:
            raise WorkbenchClosedError()

    def _load(self) -> None:
        records = self._store.records()
        # Nested contexts and evidence consume serials without adding rows.
        # Recover their high-water mark too, including incomplete operations.
        self._counter = len(records)

        def observe(identity: Id) -> None:
            match = re.search(r"-([0-9]{6,12})$", identity.value)
            if match:
                self._counter = max(self._counter, int(match[1]))

        for record in records:
            observe(record.id)
            if isinstance(record.payload, ResearchClaim):
                if record.payload.context:
                    observe(record.payload.context.id)
                for bundle in record.payload.evidence:
                    observe(bundle.evidence.id)
                    observe(bundle.observation.id)
                    observe(bundle.observation.artifact)

        anchors = [
            cast(ProvenanceAnchor, item.payload)
            for item in records
            if isinstance(item.payload, ProvenanceAnchor)
        ]
        pending = list(anchors)
        while pending:
            progressed = False
            for anchor in tuple(pending):
                if (
                    anchor.parent is None
                    or self._lineage.latest_anchor(anchor.parent.record) is not None
                ):
                    self._lineage.append_anchor(anchor)
                    pending.remove(anchor)
                    progressed = True
            if not progressed:
                raise ResearchInputError(
                    "Stored provenance anchors contain an unresolved parent. "
                    "Inspect the database before continuing; no records were modified."
                )

        root_id = Id(IdKind.PROVENANCE, _slug(self.provenance_label))
        loaded_root = self._lineage.latest_anchor(root_id)
        if loaded_root is None:
            root = ProvenanceAnchor(
                id=root_id,
                version=Version(1),
                label=self.provenance_label,
                parent=None,
            )
            self._lineage.append_anchor(root)
            self._root = root
            self._persist_anchor(root)
        else:
            self._root = loaded_root

        for item in records:
            payload = item.payload
            if isinstance(payload, ProvenanceEntity):
                self._lineage.append_entity(payload)
                self._entities[payload.id] = payload
            elif isinstance(payload, ResearchClaim):
                self._claims.setdefault(payload.id, []).append(payload)
                if payload.context is not None:
                    for dimension in payload.context.dimensions:
                        self._properties.setdefault(
                            dimension.property.label.casefold(), dimension.property
                        )
        for history in self._claims.values():
            history.sort(key=lambda claim: claim.version)

    def _next_serial(self) -> int:
        self._counter += 1
        return self._counter

    def _new_id(self, kind: IdKind, prefix: str) -> Id:
        return Id(kind, f"{_slug(prefix)}-{self._next_serial():06d}")

    def _persist_anchor(self, anchor: ProvenanceAnchor) -> None:
        provenance = anchor.parent or ProvenanceRef(anchor.id)
        self._store.append_record(
            Record(
                id=anchor.id,
                version=anchor.version,
                provenance=provenance,
                timestamp=anchor.timestamp,
                payload=anchor,
            )
        )

    def _persist(self, payload: _VersionedPayload) -> None:
        self._store.append_record(
            Record(
                id=payload.id,
                version=payload.version,
                provenance=payload.provenance,
                timestamp=payload.timestamp,
                payload=payload,
            )
        )

    def _activity_anchor(
        self, action: str, note: str | None = None
    ) -> ProvenanceAnchor:
        label = _text(note or action.replace("-", " "), "provenance note")
        anchor = ProvenanceAnchor(
            id=self._new_id(IdKind.PROVENANCE, action),
            version=Version(1),
            label=label,
            parent=ProvenanceRef(self._root.id),
        )
        self._lineage.append_anchor(anchor)
        self._persist_anchor(anchor)
        return anchor

    def record_activity(self, label: str) -> ProvenanceRef:
        """Append an application activity under this session's lineage root."""
        self._require_open()
        return ProvenanceRef(
            self._activity_anchor("application", _text(label, "activity")).id
        )

    @staticmethod
    def _coerce_claim_id(value: ResearchClaim | Id | str) -> Id:
        if isinstance(value, ResearchClaim):
            return value.id
        if isinstance(value, Id):
            if value.kind is not IdKind.CLAIM:
                raise ResearchInputError(
                    f"Expected a CLAIM identity, received {value.kind.value}."
                )
            return value
        if isinstance(value, str):
            return Id(IdKind.CLAIM, value)
        raise ResearchInputError(
            "A claim argument must be a ResearchClaim, CLAIM Id, or claim ID string."
        )

    def _latest_for_update(self, claim: ResearchClaim | Id | str) -> ResearchClaim:
        latest = self.get_claim(claim)
        if isinstance(claim, ResearchClaim) and claim.version != latest.version:
            raise StaleClaimRevisionError(claim.id, claim.version, latest.version)
        return latest

    def create_entity(
        self,
        label: str,
        *,
        entity_id: str | Id | None = None,
        provenance_note: str | None = None,
    ) -> ProvenanceEntity:
        """Create and immediately persist a versioned provenance entity."""

        self._require_open()
        clean_label = _text(label, "entity label")
        if entity_id is None:
            id = self._new_id(IdKind.ENTITY, clean_label)
        elif isinstance(entity_id, str):
            id = Id(IdKind.ENTITY, entity_id)
        elif isinstance(entity_id, Id) and entity_id.kind is IdKind.ENTITY:
            id = entity_id
        else:
            raise ResearchInputError(
                "entity_id must be an ENTITY Id, a string, or omitted."
            )
        if id in self._entities:
            raise ResearchInputError(
                f"Entity {id} already exists. Choose another entity_id or inspect "
                "the existing entity with entities()."
            )
        activity = self._activity_anchor("create-entity", provenance_note)
        entity = ProvenanceEntity(
            id=id,
            version=Version(1),
            provenance=ProvenanceRef(activity.id),
            timestamp=activity.timestamp,
            label=clean_label,
        )
        self._lineage.append_entity(entity)
        self._entities[id] = entity
        self._persist(entity)
        return entity

    def entities(self) -> tuple[ProvenanceEntity, ...]:
        """Return entities in stable identity order."""

        self._require_open()
        return tuple(sorted(self._entities.values(), key=lambda item: item.id.value))

    def submit_claim(
        self,
        *,
        subject: str | ProvenanceEntity,
        predicate: str,
        object: str | ProvenanceEntity,
        claim_id: str | Id | None = None,
        provenance_note: str | None = None,
    ) -> ResearchClaim:
        """Create and persist an immutable first claim revision."""

        self._require_open()
        clean_subject, subject_entity = self._claim_endpoint(subject, "claim subject")
        clean_predicate = _text(predicate, "claim predicate")
        clean_object, object_entity = self._claim_endpoint(object, "claim object")
        if claim_id is None:
            id = self._new_id(IdKind.CLAIM, clean_subject)
        elif isinstance(claim_id, str):
            id = Id(IdKind.CLAIM, claim_id)
        elif isinstance(claim_id, Id) and claim_id.kind is IdKind.CLAIM:
            id = claim_id
        else:
            raise ResearchInputError(
                "claim_id must be a CLAIM Id, a string, or omitted."
            )
        if id in self._claims:
            raise ResearchInputError(
                f"Claim {id} already exists. Use get_claim() or choose a new claim_id."
            )
        activity = self._activity_anchor("submit-claim", provenance_note)
        claim = ResearchClaim(
            id=id,
            version=Version(1),
            provenance=ProvenanceRef(activity.id),
            timestamp=activity.timestamp,
            subject=clean_subject,
            predicate=clean_predicate,
            object=clean_object,
            subject_entity=subject_entity,
            object_entity=object_entity,
        )
        self._claims[id] = [claim]
        self._persist(claim)
        return claim

    def _claim_endpoint(
        self, value: str | ProvenanceEntity, name: str
    ) -> tuple[str, Id | None]:
        if isinstance(value, ProvenanceEntity):
            known = self._entities.get(value.id)
            if known != value:
                raise ResearchInputError(
                    f"{name} entity {value.id} is not the current entity in this "
                    "workbench. Create or retrieve it from this CEG instance."
                )
            return value.label, value.id
        return _text(value, name), None

    def get_claim(self, claim: ResearchClaim | Id | str) -> ResearchClaim:
        """Return the latest immutable revision of a claim."""

        self._require_open()
        id = self._coerce_claim_id(claim)
        history = self._claims.get(id)
        if not history:
            raise ClaimNotFoundError(id)
        return history[-1]

    def claims(self) -> tuple[ResearchClaim, ...]:
        """Return latest claim revisions in stable identity order."""

        self._require_open()
        return tuple(
            self._claims[id][-1]
            for id in sorted(self._claims, key=lambda item: item.value)
        )

    def claim_history(
        self, claim: ResearchClaim | Id | str
    ) -> tuple[ResearchClaim, ...]:
        """Return every immutable revision, oldest first."""

        self._require_open()
        id = self._coerce_claim_id(claim)
        history = self._claims.get(id)
        if not history:
            raise ClaimNotFoundError(id)
        return tuple(history)

    def _record_revision(self, claim: ResearchClaim) -> ResearchClaim:
        self._claims[claim.id].append(claim)
        self._persist(claim)
        return claim

    def _property(self, key: str) -> Property:
        clean_key = _text(key, "context dimension name")
        normalized = clean_key.casefold()
        existing = self._properties.get(normalized)
        if existing is not None:
            return existing
        property = Property(
            id=Id(IdKind.ONTOLOGY_PROPERTY, f"context-dimension:{_slug(clean_key)}"),
            version=Version(1),
            provenance=ProvenanceRef(self._root.id),
            timestamp=self._root.timestamp,
            label=clean_key,
            definition=f"Research context dimension named {clean_key}",
            property_kind=PropertyKind.DATATYPE,
            status=PropertyStatus.PROPOSED,
        )
        self._properties[normalized] = property
        return property

    def _definition(self, key: str, text: str) -> Definition:
        clean_text = _text(text, f"definition for {key}")
        term = Term(
            id=Id(IdKind.ONTOLOGY_TERM, f"context-definition:{_slug(key)}"),
            version=Version(1),
            provenance=ProvenanceRef(self._root.id),
            timestamp=self._root.timestamp,
            label=key,
            definition=clean_text,
            term_kind=TermKind.TERM,
            status=TermStatus.PROPOSED,
        )
        return Definition(term=term, text=clean_text)

    def add_context(
        self,
        claim: ResearchClaim | Id | str,
        dimensions: Mapping[str, str],
        *,
        definitions: Mapping[str, str] | None = None,
        label: str | None = None,
        provenance_note: str | None = None,
    ) -> ResearchClaim:
        """Attach a complete context as a new immutable claim revision."""

        self._require_open()
        current = self._latest_for_update(claim)
        if not isinstance(dimensions, Mapping) or not dimensions:
            raise ResearchInputError(
                "dimensions must be a non-empty mapping such as "
                "{'reference frame': 'heliocentric'}. Use the literal value "
                "'unknown' when a dimension is unresolved."
            )
        if len(dimensions) > MAX_ITEMS:
            raise ResearchInputError(
                f"A context may contain at most {MAX_ITEMS} dimensions."
            )
        definition_values = definitions or {}
        unknown_definitions = set(definition_values) - set(dimensions)
        if unknown_definitions:
            names = ", ".join(sorted(unknown_definitions))
            raise ResearchInputError(
                f"Definitions were supplied for absent dimensions: {names}. "
                "Add those dimensions or remove the extra definitions."
            )
        activity = self._activity_anchor("add-context", provenance_note)
        values: list[Dimension] = []
        for key, value in dimensions.items():
            clean_key = _text(key, "context dimension name")
            clean_value = _text(value, f"value for context dimension {clean_key}")
            definition = (
                self._definition(clean_key, definition_values[clean_key])
                if clean_key in definition_values
                else None
            )
            values.append(
                Dimension(
                    property=self._property(clean_key),
                    value=clean_value,
                    definition=definition,
                )
            )
        context = Context(
            id=self._new_id(IdKind.CONTEXT, f"{current.id.value}-context"),
            version=Version(1),
            provenance=ProvenanceRef(activity.id),
            timestamp=activity.timestamp,
            dimensions=tuple(values),
            label=_text(label, "context label") if label is not None else None,
        )
        revision = replace(
            current,
            version=_next_version(current.version),
            provenance=ProvenanceRef(activity.id),
            timestamp=activity.timestamp,
            context=context,
        )
        return self._record_revision(revision)

    @staticmethod
    def _direction(value: EvidenceDirection | str | None) -> EvidenceDirection | None:
        if value is None or isinstance(value, EvidenceDirection):
            return value
        if isinstance(value, str):
            try:
                return EvidenceDirection(value.strip().lower())
            except ValueError as exc:
                allowed = ", ".join(item.value for item in EvidenceDirection)
                raise ResearchInputError(
                    f"Unknown evidence direction {value!r}. Use one of {allowed}, "
                    "or None when direction is not stated."
                ) from exc
        raise ResearchInputError(
            "direction must be EvidenceDirection, a supported string, or None."
        )

    def add_evidence(
        self,
        claim: ResearchClaim | Id | str,
        *,
        source: str,
        observation: str,
        direction: EvidenceDirection | str | None = None,
        label: str | None = None,
        copies: EvidenceBundle | None = None,
        provenance_note: str | None = None,
    ) -> EvidenceBundle:
        """Attach evidence and its exact observation/source link to a claim."""

        self._require_open()
        current = self._latest_for_update(claim)
        clean_source = _text(source, "evidence source")
        clean_observation = _text(observation, "observation")
        activity = self._activity_anchor("add-evidence", provenance_note)
        source_id = self._new_id(IdKind.SOURCE, clean_source)
        observation_record = Observation(
            id=self._new_id(IdKind.OBSERVATION, "observation"),
            version=Version(1),
            provenance=ProvenanceRef(activity.id),
            timestamp=activity.timestamp,
            artifact=source_id,
            label=clean_observation,
        )
        evidence_id = self._new_id(IdKind.EVIDENCE, "evidence")
        evidence_record = Evidence(
            id=evidence_id,
            version=Version(1),
            provenance=ProvenanceRef(activity.id),
            timestamp=activity.timestamp,
            observation=observation_record.id,
            observation_version=observation_record.version,
            claim=current.id,
            link=SourceLink(
                item=evidence_id,
                source=source_id,
                copies=copies.evidence.id if copies is not None else None,
                copies_version=(
                    copies.evidence.version if copies is not None else None
                ),
            ),
            direction=self._direction(direction),
            label=(
                _text(label, "evidence label")
                if label is not None
                else clean_observation
            ),
        )
        bundle = EvidenceBundle(
            observation=observation_record,
            evidence=evidence_record,
            source_label=clean_source,
        )
        revision = replace(
            current,
            version=_next_version(current.version),
            provenance=ProvenanceRef(activity.id),
            timestamp=activity.timestamp,
            evidence=(*current.evidence, bundle),
        )
        self._record_revision(revision)
        return bundle

    def link_claims(
        self,
        claim: ResearchClaim | Id | str,
        depends_on: ResearchClaim | Id | str,
        *,
        provenance_note: str | None = None,
    ) -> ResearchClaim:
        """Record an exact dependency without asserting that it is valid or true."""

        self._require_open()
        current = self._latest_for_update(claim)
        dependency = self.get_claim(depends_on).ref
        if dependency.id == current.id:
            raise ResearchInputError("A claim cannot depend on itself.")
        if any(item.id == dependency.id for item in current.dependencies):
            raise ResearchInputError(
                f"Claim {current.id} already depends on {dependency.id}."
            )
        activity = self._activity_anchor("link-claims", provenance_note)
        revision = replace(
            current,
            version=_next_version(current.version),
            provenance=ProvenanceRef(activity.id),
            timestamp=activity.timestamp,
            dependencies=(*current.dependencies, dependency),
        )
        return self._record_revision(revision)

    def graph(self) -> Graph:
        """Build a reproducible graph projection of current claim revisions."""

        self._require_open()
        claims = self.claims()
        nodes = tuple(
            Node(
                id=Id(IdKind.NODE, f"claim:{claim.id.value}"),
                version=claim.version,
                provenance=claim.provenance,
                timestamp=claim.timestamp,
                label=claim.statement,
                entity=claim.id,
                entity_version=claim.version,
            )
            for claim in claims
        )
        by_claim = {
            claim.id: node.id for claim, node in zip(claims, nodes, strict=True)
        }
        dependency_term = Term(
            id=Id(IdKind.ONTOLOGY_TERM, "depends-on"),
            version=Version(1),
            provenance=ProvenanceRef(self._root.id),
            timestamp=self._root.timestamp,
            label="depends on",
            definition="The source claim records an exact dependency on the target claim.",
            term_kind=TermKind.PROPERTY,
            status=TermStatus.PROPOSED,
        )
        edges: list[Edge] = []
        for claim in claims:
            for dependency in claim.dependencies:
                target = by_claim.get(dependency.id)
                if target is None:
                    continue
                edges.append(
                    Edge(
                        id=Id(
                            IdKind.EDGE,
                            f"dependency:{claim.id.value}:{dependency.id.value}",
                        ),
                        version=claim.version,
                        provenance=claim.provenance,
                        timestamp=claim.timestamp,
                        source=by_claim[claim.id],
                        target=target,
                        relation=dependency_term,
                        label="depends on",
                    )
                )
        graph_revision = sum(len(history) for history in self._claims.values())
        return Graph(
            id=Id(IdKind.GRAPH, "research-workbench"),
            version=Version(1, 0, graph_revision),
            provenance=ProvenanceRef(self._root.id),
            timestamp=self._root.timestamp,
            nodes=nodes,
            edges=tuple(edges),
            label="CEG research workbench claims",
        )

    def query(self, text: str, *, max_results: int = 10) -> SearchResult:
        """Run the public lexical retrieval baseline over current claims."""

        self._require_open()
        clean = _text(text, "query")
        if isinstance(max_results, bool) or not isinstance(max_results, int):
            raise ResearchInputError("max_results must be a positive integer.")
        if not 1 <= max_results <= 1_000:
            raise ResearchInputError("max_results must be between 1 and 1000.")
        terms = tuple(dict.fromkeys(token.lower() for token in _TOKENS.findall(clean)))
        if not terms:
            raise ResearchInputError(
                "The query contains no searchable letters or numbers. Add at least "
                "one lexical search term."
            )
        if len(terms) > 64:
            raise ResearchInputError(
                "The query contains more than 64 distinct terms. Narrow the query."
            )
        graph = self.graph()
        query_anchor = self._activity_anchor("define-query", f"query: {clean}")
        query = Query(
            id=self._new_id(IdKind.QUERY, "research-query"),
            version=Version(1),
            provenance=ProvenanceRef(query_anchor.id),
            timestamp=query_anchor.timestamp,
            terms=terms,
            max_candidates=max_results,
        )
        activity_anchor = self._activity_anchor(
            "retrieve-claims", "lexical claim retrieval"
        )
        activity = RetrievalActivity(
            id=self._new_id(IdKind.ACTIVITY, "retrieval"),
            version=Version(1),
            provenance=ProvenanceRef(activity_anchor.id),
            timestamp=activity_anchor.timestamp,
            method="ceg.retrieval.lexical-v1",
        )
        ranking = retrieve(graph, query, activity)
        recalled: list[ResearchClaim] = []
        for candidate in ranking.candidates:
            if candidate.entity is None:
                continue
            history = self._claims.get(candidate.entity)
            if history is None or candidate.entity_version is None:
                continue
            match = next(
                (
                    claim
                    for claim in history
                    if claim.version == candidate.entity_version
                ),
                None,
            )
            if match is not None:
                recalled.append(match)
        return SearchResult(clean, ranking, tuple(recalled))

    def compare_claim_contexts(
        self,
        left: ResearchClaim | Id | str,
        right: ResearchClaim | Id | str,
    ) -> CompatibilityResult:
        """Compare exact contexts without treating mismatch as contradiction."""

        self._require_open()
        left_claim = self.get_claim(left)
        right_claim = self.get_claim(right)
        if left_claim.context is None:
            raise ClaimContextMissingError(left_claim.id)
        if right_claim.context is None:
            raise ClaimContextMissingError(right_claim.id)
        activity_anchor = self._activity_anchor(
            "compare-contexts", "context comparison"
        )
        activity = ComparisonActivity(
            id=self._new_id(IdKind.ACTIVITY, "context-comparison"),
            version=Version(1),
            provenance=ProvenanceRef(activity_anchor.id),
            timestamp=activity_anchor.timestamp,
            method="ceg.context.exact-v1",
        )
        return compare_contexts(left_claim.context, right_claim.context, activity)

    @staticmethod
    def _literal(value: str) -> Literal:
        clean = _text(value, "literal")
        lowered = clean.casefold()
        if lowered.startswith("not "):
            return Literal(clean[4:].strip(), negated=True)
        return Literal(clean)

    def reason(
        self,
        claim: ResearchClaim | Id | str,
        *,
        target: str,
        facts: Sequence[str],
        rules: Sequence[tuple[str, Sequence[str], str]],
        max_steps: int = 256,
    ) -> EntailmentResult:
        """Run bounded public Horn reasoning over explicitly supplied premises."""

        self._require_open()
        current = self.get_claim(claim)
        if current.context is None:
            raise ClaimContextMissingError(current.id)
        if not isinstance(facts, Sequence) or isinstance(facts, (str, bytes)):
            raise ResearchInputError("facts must be a sequence of literal strings.")
        if not isinstance(rules, Sequence) or isinstance(rules, (str, bytes)):
            raise ResearchInputError(
                "rules must contain (name, premises, conclusion) tuples."
            )
        if isinstance(max_steps, bool) or not isinstance(max_steps, int):
            raise ResearchInputError("max_steps must be a positive integer.")
        graph = self.graph()
        theory_anchor = self._activity_anchor("define-theory", "symbolic theory input")
        parsed_rules: list[Rule] = []
        for item in rules:
            if not isinstance(item, tuple) or len(item) != 3:
                raise ResearchInputError(
                    "Each rule must be (name, premises, conclusion)."
                )
            name, premises, conclusion = item
            if not isinstance(premises, Sequence) or isinstance(premises, (str, bytes)):
                raise ResearchInputError(
                    f"Rule {name!r} premises must be a sequence of strings."
                )
            parsed_rules.append(
                Rule(
                    name=_text(name, "rule name"),
                    premises=tuple(self._literal(value) for value in premises),
                    conclusion=self._literal(conclusion),
                )
            )
        theory = TheoryInput(
            id=self._new_id(IdKind.QUERY, "symbolic-theory"),
            version=Version(1),
            provenance=ProvenanceRef(theory_anchor.id),
            timestamp=theory_anchor.timestamp,
            claim=current.id,
            claim_version=current.version,
            target=self._literal(target),
            facts=tuple(self._literal(value) for value in facts),
            rules=tuple(parsed_rules),
            graph=graph,
            context=current.context,
        )
        profile_anchor = self._activity_anchor("select-logic", "Horn forward profile")
        profile = LogicProfile(
            id=self._new_id(IdKind.MODEL, "horn-forward-profile"),
            version=Version(1),
            provenance=ProvenanceRef(profile_anchor.id),
            timestamp=profile_anchor.timestamp,
            logic=LogicKind.HORN_FORWARD,
            max_steps=max_steps,
        )
        activity_anchor = self._activity_anchor("reason", "symbolic reasoning run")
        activity = SymbolicActivity(
            id=self._new_id(IdKind.ACTIVITY, "symbolic-reasoning"),
            version=Version(1),
            provenance=ProvenanceRef(activity_anchor.id),
            timestamp=activity_anchor.timestamp,
            method="ceg.reasoning.horn-forward-v1",
        )
        result = infer(theory, profile, activity)
        self._reasoning.setdefault(current.id, []).append(result)
        return result

    def analyze(self, claim: ResearchClaim | Id | str) -> ClaimAnalysis:
        """Explain recorded state without converting evidence or retrieval to truth."""

        self._require_open()
        current = self.get_claim(claim)
        reasoning = self._reasoning.get(current.id, [])
        latest_reasoning = reasoning[-1] if reasoning else None
        if current.context is None:
            status = AnalysisStatus.UNDERSPECIFIED
        elif latest_reasoning is None:
            status = AnalysisStatus.UNVERIFIED
        elif latest_reasoning.status is EntailmentStatus.ENTAILED:
            status = AnalysisStatus.CONDITIONAL
        elif latest_reasoning.status in (
            EntailmentStatus.CONTRADICTED,
            EntailmentStatus.BOTH,
        ):
            status = AnalysisStatus.CONTESTED
        else:
            status = AnalysisStatus.UNKNOWN

        def selected(direction: EvidenceDirection | None) -> tuple[EvidenceBundle, ...]:
            return tuple(
                item
                for item in current.evidence
                if item.evidence.direction is direction
            )

        limitations = (
            "Evidence directions are recorded declarations, not truth labels.",
            "Lexical retrieval scores are not used as epistemic confidence.",
            (
                "No reasoning result is recorded for this session."
                if latest_reasoning is None
                else "Reasoning is conditional on the explicit facts, rules, and context."
            ),
        )
        return ClaimAnalysis(
            claim=current,
            status=status,
            supporting_evidence=selected(EvidenceDirection.SUPPORT),
            weakening_evidence=selected(EvidenceDirection.WEAKEN),
            neutral_evidence=selected(EvidenceDirection.NEUTRAL),
            unstated_evidence=selected(None),
            reasoning=latest_reasoning,
            limitations=limitations,
        )

    def provenance_of(self, value: object) -> ProvenanceTrail:
        """Resolve an object's provenance anchor to the local root."""

        self._require_open()
        provenance = getattr(value, "provenance", None)
        if not isinstance(provenance, ProvenanceRef):
            raise ResearchInputError(
                "The supplied value has no CEG ProvenanceRef. Pass a claim, entity, "
                "context, evidence record, ranking, or reasoning result."
            )
        anchors: list[ProvenanceAnchor] = []
        current = self._lineage.latest_anchor(provenance.record)
        visited: set[Id] = set()
        while current is not None and current.id not in visited:
            anchors.append(current)
            visited.add(current.id)
            if current.parent is None:
                break
            current = self._lineage.latest_anchor(current.parent.record)
        return ProvenanceTrail(tuple(anchors))

    def load_dataset(self, path: str | Path) -> DatasetSummary:
        """Load the documented research-fixture JSON format into this workbench."""

        self._require_open()
        from .dataset import load_dataset

        return load_dataset(self, path)
