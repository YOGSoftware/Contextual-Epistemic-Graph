"""Retrieval: deterministic lexical candidate recall baseline.

The retrieval contract exposes candidate recall over a :class:`Graph` under a
distinct, auditable :class:`RetrievalActivity`. :func:`retrieve` builds a
reproducible derived index over the graph revision, recalls every graph node
whose label tokens match at least one normalized query term, scores each
candidate by the fraction of query terms matched, and returns a
:class:`Ranking` carrying the ordered :class:`Candidate` records.

Semantics (a CEG baseline decision, not hard-coded example behavior):

- Terms and labels are normalized identically (lowercase, tokenized on
  non-alphanumeric runs), so recall is deterministic. Query terms are treated as
  single tokens: a term must normalize to exactly one token, so a multi-word or
  punctuation-only term is a typed failure, not a silent abstention. Duplicate
  normalized terms are deduplicated before scoring.
- The score is a *recall* match score (fraction of query terms matched), never
  a truth verdict (docs/AI_ARCHITECTURE.md: retrieval finds candidates; task
  modules classify them). It is not confidence, consensus, or credibility.
- Ordering is deterministic: score descending, then recalled node Id value
  ascending.
- An empty candidate set is a legitimate abstention, not an error ("unknown is
  valid"). Resource exhaustion is a typed failure, never silence.
- The index is a derived, reproducible, non-canonical projection
  (docs/KNOWLEDGE_GRAPH.md); its :class:`IndexVersion` is content-addressed so
  reproducing the index from the same graph revision yields the same identity.

Lexical recall is the documented starting baseline; semantic, graph, citation,
and hybrid adapters are open decisions pending benchmark
(docs/ROADMAP.md phase 2: "lexical/semantic/graph adapters / Recall@k").
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version
from graph import Graph

from .candidate import Candidate
from .index import IndexVersion
from .object import RetrievalObject
from .query import Query
from .ranking import Ranking

__all__ = ["RetrievalActivity", "retrieve"]

MAX_METHOD_LENGTH = 256
MAX_TERMS = 1_024

_TOKEN_SPLIT = re.compile(r"[^a-z0-9]+")


def _normalize_term(text: str) -> str:
    """Canonical single token: lowercase, whitespace-stripped, token-split.

    Terms are normalized identically to label tokens (lowercase, split on
    non-alphanumeric runs) so a term like ``"lion!"`` normalizes to the label
    token ``"lion"``. A term must be a single token: it must normalize to
    exactly one non-empty token, so an ambiguous multi-word term such as
    ``"lion inhabits"`` is a typed failure, not a silent abstention.
    """
    token = text.lower().strip()
    if token == "":
        raise MalformedInputError("term is empty after normalization")
    tokens = [t for t in (_TOKEN_SPLIT.split(token) or []) if t]
    if len(tokens) != 1:
        raise MalformedInputError(f"term must be a single token, got {text!r}")
    return tokens[0]


def _label_tokens(label: str) -> set[str]:
    """The normalized token set of an external label (untrusted text)."""
    # Lowercase first so uppercase letters are not treated as separators by the
    # ``[^a-z0-9]+`` split.
    lower = label.lower()
    return {tok for tok in (_TOKEN_SPLIT.split(lower) or []) if tok}


@dataclass(frozen=True, kw_only=True)
class RetrievalActivity(RetrievalObject):
    """The distinct activity that performs one candidate recall."""

    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                f"RetrievalActivity.id must be an ACTIVITY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                f"RetrievalActivity.method must be a non-empty str, got {self.method!r}"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"RetrievalActivity.method exceeds {MAX_METHOD_LENGTH} chars"
            )


def _index_id(graph: Graph, term_nodes: dict[str, tuple[Id, ...]]) -> Id:
    # Content-addressed: binds the graph revision and the sorted term->node
    # mapping, so reproducing the index from the same revision yields the same
    # identity and distinct revisions never collapse to one Id.
    content = "\x1f".join(
        f"{term}:{','.join(sorted(n.value for n in nodes))}"
        for term, nodes in sorted(term_nodes.items())
    )
    digest = hashlib.sha256(
        (
            f"{graph.id.kind.value}:{graph.id.value}@{graph.version}\x1f{content}"
        ).encode()
    ).hexdigest()
    hint = graph.id.value[:128]
    return Id(IdKind.INDEX_VERSION, f"index:{hint}:{digest}")


def _candidate_id(
    activity: RetrievalActivity,
    graph: Graph,
    query: Query,
    node: Id,
    entity: Id | None,
    entity_version: Version | None,
    matched: tuple[str, ...],
) -> Id:
    # Binds the activity, graph/query revisions, the recalled node, and its
    # matched terms so distinct recalls never share an Id and long ids cannot
    # overflow the core id limit (DoS guard).
    matched_sorted = ",".join(matched)
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{graph.id.kind.value}:{graph.id.value}@{graph.version}\x1f"
            f"{query.id.kind.value}:{query.id.value}@{query.version}\x1f"
            f"{node.kind.value}:{node.value}\x1f{entity!r}@{entity_version!r}\x1f"
            f"{matched_sorted}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.CANDIDATE, f"candidate:{hint}:{digest}")


def _ranking_id(
    activity: RetrievalActivity,
    graph: Graph,
    query: Query,
    index: IndexVersion,
) -> Id:
    # Binds the activity and graph/query/index revisions so two distinct recalls
    # under the same activity never collapse to one Id.
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{graph.id.kind.value}:{graph.id.value}@{graph.version}\x1f"
            f"{query.id.kind.value}:{query.id.value}@{query.version}\x1f"
            f"{index.id.kind.value}:{index.id.value}@{index.version}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RANKING, f"ranking:{hint}:{digest}")


def retrieve(
    graph: Graph,
    query: Query,
    activity: RetrievalActivity,
) -> Ranking:
    """Recall and rank candidate graph nodes matching ``query`` terms.

    Deterministic over immutable inputs. Raises :class:`MalformedInputError`
    when arguments are not the required types, the activity shares an input's
    provenance reference, or a query term is empty / not a single token after
    normalization; raises :class:`ResourceLimitError` when the derived index
    exceeds a resource bound. An empty candidate set is a valid abstention.

    Normalized query terms are deduplicated before scoring, so a query with
    duplicate terms (e.g. ``("lion", "LION")``) scores a matching node once,
    at full fraction, with no repeated matched-term entries.
    """

    if not isinstance(graph, Graph):
        raise MalformedInputError(f"retrieve graph must be a Graph, got {graph!r}")
    if not isinstance(query, Query):
        raise MalformedInputError(f"retrieve query must be a Query, got {query!r}")
    if not isinstance(activity, RetrievalActivity):
        raise MalformedInputError(
            f"retrieve activity must be a RetrievalActivity, got {activity!r}"
        )
    if activity.provenance in (graph.provenance, query.provenance):
        raise MalformedInputError(
            "retrieval activity provenance must be distinct from input provenance"
        )
    if any(activity.provenance == node.provenance for node in graph.nodes):
        raise MalformedInputError(
            "retrieval activity provenance must be distinct from node provenance"
        )

    norm_terms = list(dict.fromkeys(_normalize_term(t) for t in query.terms))

    # Build the derived index: normalized label token -> nodes bearing it, and
    # each node's token set for recall (computed once per node).
    term_nodes: dict[str, tuple[Id, ...]] = {}
    node_tokens: dict[Id, set[str]] = {}
    for node in graph.nodes:
        tokens = _label_tokens(node.label)
        node_tokens[node.id] = tokens
        for token in tokens:
            term_nodes.setdefault(token, ())
            term_nodes[token] = term_nodes[token] + (node.id,)
    if len(term_nodes) > MAX_TERMS:
        raise ResourceLimitError(f"derived index exceeds {MAX_TERMS} terms")

    index = IndexVersion(
        id=_index_id(graph, term_nodes),
        graph=graph.id,
        graph_version=graph.version,
        term_count=len(term_nodes),
        node_count=len(graph.nodes),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=activity.uncertainty,
    )

    # Recall: a node is a candidate iff it matches at least one query term.
    candidates: list[Candidate] = []
    for node in graph.nodes:
        matched = tuple(sorted(t for t in norm_terms if t in node_tokens[node.id]))
        if not matched:
            continue
        score = len(matched) / len(norm_terms)
        candidates.append(
            Candidate(
                id=_candidate_id(
                    activity,
                    graph,
                    query,
                    node.id,
                    node.entity,
                    node.entity_version,
                    matched,
                ),
                node=node.id,
                node_version=node.version,
                node_provenance=node.provenance,
                score=score,
                matched_terms=matched,
                entity=node.entity,
                entity_version=node.entity_version,
                version=activity.version,
                provenance=activity.provenance,
                timestamp=activity.timestamp,
                uncertainty=activity.uncertainty,
            )
        )

    # Deterministic order: score descending, then node Id value ascending.
    candidates.sort(key=lambda c: (-c.score, c.node.value))

    # Apply the requested candidate bound (a resource limit, not an error).
    # Query.max_candidates is capped at the hard bound upstream (MAX_CANDIDATES
    # in query.py), so the ranking can never exceed it here.
    bounded = tuple(candidates[: query.max_candidates])

    return Ranking(
        id=_ranking_id(activity, graph, query, index),
        query=query.id,
        query_version=query.version,
        graph=graph.id,
        graph_version=graph.version,
        graph_provenance=graph.provenance,
        index=index,
        candidates=bounded,
        candidate_limit=query.max_candidates,
        total_matches=len(candidates),
        activity=activity.id,
        method=activity.method,
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=activity.uncertainty,
    )
