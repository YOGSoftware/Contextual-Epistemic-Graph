"""Adapters from shared fixture cases to implemented module public APIs."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from context import ComparisonActivity, Context, Definition, Dimension, compare_contexts
from core import Id, IdKind, ProvenanceRef, ResourceLimitError, Version
from evidence import (
    Evidence,
    EvidenceActivity,
    EvidenceDirection,
    SourceLink,
    assess_dependence,
    assess_evidence,
)
from graph import (
    Edge,
    Graph,
    Node,
    Query,
    TransformActivity,
    TraversalActivity,
    induce_subgraph,
    traverse,
)
from models import (
    Approximation,
    ApproximationActivity,
    Model,
    ValidityDomain,
    assess_approximation,
)
from novelty import Candidate as NoveltyCandidate
from novelty import (
    NoveltyActivity,
    PriorSelectionActivity,
    SelectionCoverage,
    assess_novelty,
    assess_selected_novelty,
    select_priors,
)
from ontology import Property, Term
from retrieval import (
    Query as RetrievalQuery,
)
from retrieval import (
    RetrievalActivity,
)
from retrieval import (
    retrieve as retrieve_candidates,
)

from .fixture_contract import FixtureCase, FixtureContractError

NOW = datetime(2026, 8, 15, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Evaluation:
    case_id: str
    module: str
    subgroup: str
    observed: str
    expected: str
    correct: bool
    abstained: bool
    preservation_failures: tuple[str, ...]
    false_conflict_risk: bool = False
    recall_at_k: float | None = None
    relevant_count: int = 0
    retrieved_count: int = 0
    reference_label: str | None = None
    reference_correct: bool | None = None
    resolved: bool | None = None


def _map(value: object, owner: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise FixtureContractError(f"{owner} must be an object")
    return value


def _tuple(value: object, owner: str) -> tuple[Any, ...]:
    if not isinstance(value, tuple):
        raise FixtureContractError(f"{owner} must be an array")
    return value


def _str(value: object, owner: str) -> str:
    if not isinstance(value, str) or not value:
        raise FixtureContractError(f"{owner} must be a non-empty string")
    return value


def _int(value: object, owner: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise FixtureContractError(f"{owner} must be an integer")
    return value


def _float_or_none(value: object, owner: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FixtureContractError(f"{owner} must be a number or null")
    result = float(value)
    if not 0.0 <= result <= 1.0:
        raise FixtureContractError(f"{owner} must be within [0, 1]")
    return result


def _version(value: object | None = None) -> Version:
    text = "1.0.0" if value is None else _str(value, "version")
    parts = text.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise FixtureContractError(f"invalid semantic version {text!r}")
    return Version(int(parts[0]), int(parts[1]), int(parts[2]))


def _provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def _property(case_id: str, raw: Mapping[str, Any]) -> Property:
    axis = _str(raw.get("axis"), "dimension.axis")
    return Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, axis),
        version=_version(raw.get("property_version")),
        provenance=_provenance(f"benchmark:{case_id}:vocabulary:{axis}"),
        timestamp=NOW,
        label=_str(raw.get("property_label", axis), "dimension.property_label"),
    )


def _context(case_id: str, role: str, raw: object) -> Context:
    record = _map(raw, f"{role} context")
    dimensions: list[Dimension] = []
    for raw_dimension in _tuple(record.get("dimensions"), "context.dimensions"):
        dimension = _map(raw_dimension, "dimension")
        axis = _str(dimension.get("axis"), "dimension.axis")
        definition_text = dimension.get("definition")
        definition = None
        if definition_text is not None:
            definition = Definition(
                Term(
                    id=Id(IdKind.ONTOLOGY_TERM, f"definition:{axis}"),
                    version=_version(dimension.get("property_version")),
                    provenance=_provenance(f"benchmark:{case_id}:definition:{axis}"),
                    timestamp=NOW,
                    label=axis,
                ),
                _str(definition_text, "dimension.definition"),
            )
        dimensions.append(
            Dimension(
                property=_property(case_id, dimension),
                value=_str(dimension.get("value"), "dimension.value"),
                definition=definition,
            )
        )
    return Context(
        id=Id(IdKind.CONTEXT, _str(record.get("id"), "context.id")),
        version=_version(record.get("version")),
        provenance=_provenance(f"benchmark:{case_id}:{role}:context"),
        timestamp=NOW,
        dimensions=tuple(dimensions),
    )


def _expected(case: FixtureCase, key: str = "outcome") -> str:
    return _str(case.expected.get(key), f"{case.case_id}.expected.{key}")


def evaluate_context(case: FixtureCase) -> Evaluation:
    if case.operation != "compare":
        raise FixtureContractError(f"unsupported context operation {case.operation!r}")
    left = _context(case.case_id, "left", case.inputs.get("left"))
    right = _context(case.case_id, "right", case.inputs.get("right"))
    activity = ComparisonActivity(
        id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:context-compare"),
        version=Version(1),
        provenance=_provenance(f"benchmark:{case.case_id}:context-activity"),
        timestamp=NOW,
        method="ceg.context.exact-equality-v1",
    )
    result = compare_contexts(left, right, activity)
    failures: list[str] = []
    if (result.left, result.left_version) != (left.id, left.version):
        failures.append("left_revision")
    if (result.right, result.right_version) != (right.id, right.version):
        failures.append("right_revision")
    if result.activity != activity.id or result.provenance != activity.provenance:
        failures.append("activity_or_provenance")
    expected = _expected(case)
    claim_conflict = case.expected.get("claim_conflict")
    false_conflict_risk = (
        claim_conflict is False and result.relation.value == "context_mismatch"
    )
    refinement = case.expected.get("refinement")
    if refinement == "left" and result.refinement != left.id:
        failures.append("refinement")
    if refinement == "right" and result.refinement != right.id:
        failures.append("refinement")
    return Evaluation(
        case_id=case.case_id,
        module=case.module,
        subgroup=case.subgroup,
        observed=result.relation.value,
        expected=expected,
        correct=result.relation.value == expected,
        abstained=result.relation.value == "underspecified",
        preservation_failures=tuple(failures),
        false_conflict_risk=false_conflict_risk,
    )


def evaluate_models(case: FixtureCase) -> Evaluation:
    if case.operation != "assess_approximation":
        raise FixtureContractError(f"unsupported models operation {case.operation!r}")
    narrow_version = _version(case.inputs.get("narrow_version"))
    broad_version = _version(case.inputs.get("broad_version"))
    broad_id = Id(IdKind.MODEL, f"benchmark:{case.case_id}:broad")
    validity = None
    if case.inputs.get("validity_context") is not None:
        validity = ValidityDomain(
            "fixture validity domain",
            context=_context(
                case.case_id,
                "validity",
                case.inputs.get("validity_context"),
            ),
        )
    declaration = _str(case.inputs.get("declaration"), "declaration")
    approximations: tuple[Approximation, ...]
    if declaration == "none":
        approximations = ()
    elif declaration == "exact":
        approximations = (Approximation(broad_id, broad_version, validity),)
    elif declaration == "wrong_version":
        approximations = (
            Approximation(broad_id, Version(broad_version.major + 1), validity),
        )
    elif declaration == "wrong_model":
        approximations = (
            Approximation(
                Id(IdKind.MODEL, f"benchmark:{case.case_id}:other"),
                broad_version,
                validity,
            ),
        )
    else:
        raise FixtureContractError(f"unsupported declaration {declaration!r}")
    narrow = Model(
        id=Id(IdKind.MODEL, f"benchmark:{case.case_id}:narrow"),
        version=narrow_version,
        provenance=_provenance(f"benchmark:{case.case_id}:narrow-source"),
        timestamp=NOW,
        assumptions=(),
        parameters=(),
        predictions=(),
        approximations=approximations,
    )
    broad = Model(
        id=broad_id,
        version=broad_version,
        provenance=_provenance(f"benchmark:{case.case_id}:broad-source"),
        timestamp=NOW,
        assumptions=(),
        parameters=(),
        predictions=(),
    )
    activity = ApproximationActivity(
        id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:model-assessment"),
        version=Version(1),
        provenance=_provenance(f"benchmark:{case.case_id}:model-activity"),
        timestamp=NOW,
        method="ceg.models.declared-approximation-v1",
    )
    result = assess_approximation(narrow, broad, activity)
    failures: list[str] = []
    if (result.narrow, result.narrow_version) != (narrow.id, narrow.version):
        failures.append("narrow_revision")
    if (result.broad, result.broad_version) != (broad.id, broad.version):
        failures.append("broad_revision")
    if result.activity != activity.id or result.provenance != activity.provenance:
        failures.append("activity_or_provenance")
    if len(result.validity) != _int(
        case.expected.get("validity_count"), "expected.validity_count"
    ):
        failures.append("validity")
    if result.validity and (
        validity is None or result.validity[0].context is not validity.context
    ):
        failures.append("context")
    expected = _expected(case)
    return Evaluation(
        case_id=case.case_id,
        module=case.module,
        subgroup=case.subgroup,
        observed=result.relation.value,
        expected=expected,
        correct=result.relation.value == expected,
        abstained=result.relation.value == "underspecified",
        preservation_failures=tuple(failures),
    )


def _evidence_item(
    case_id: str,
    item_id: str,
    source: str,
    *,
    direction: EvidenceDirection | None = None,
    copies: str | None = None,
) -> Evidence:
    identifier = Id(IdKind.EVIDENCE, f"benchmark:{case_id}:{item_id}")
    return Evidence(
        id=identifier,
        version=Version(2),
        provenance=_provenance(f"benchmark:{case_id}:{item_id}:source"),
        timestamp=NOW,
        observation=Id(IdKind.OBSERVATION, f"benchmark:{case_id}:obs:{item_id}"),
        observation_version=Version(1),
        claim=Id(IdKind.CLAIM, f"benchmark:{case_id}:claim"),
        link=SourceLink(
            item=identifier,
            source=Id(IdKind.SOURCE, f"benchmark:{case_id}:source:{source}"),
            copies=(
                Id(IdKind.EVIDENCE, f"benchmark:{case_id}:{copies}")
                if copies is not None
                else None
            ),
            copies_version=Version(2) if copies is not None else None,
        ),
        direction=direction,
        label=item_id,
    )


def evaluate_evidence(case: FixtureCase) -> Evaluation:
    activity = EvidenceActivity(
        id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:evidence-assessment"),
        version=Version(1),
        provenance=_provenance(f"benchmark:{case.case_id}:evidence-activity"),
        timestamp=NOW,
        method=f"ceg.evidence.{case.operation}-v1",
    )
    failures: list[str] = []
    if case.operation == "bearing":
        raw_direction = case.inputs.get("direction")
        direction = (
            EvidenceDirection(_str(raw_direction, "direction"))
            if raw_direction is not None
            else None
        )
        item = _evidence_item(
            case.case_id,
            "item",
            "source",
            direction=direction,
        )
        bearing_result = assess_evidence(item, activity)
        observed = bearing_result.bearing.value
        abstained = observed == "unknown"
        if (bearing_result.evidence, bearing_result.evidence_version) != (
            item.id,
            item.version,
        ):
            failures.append("evidence_revision")
        if bearing_result.claim != item.claim:
            failures.append("claim")
        result_activity = bearing_result.activity
        result_provenance = bearing_result.provenance
    elif case.operation == "dependence":
        items: list[Evidence] = []
        for raw_item in _tuple(case.inputs.get("items"), "items"):
            item_record = _map(raw_item, "evidence item")
            items.append(
                _evidence_item(
                    case.case_id,
                    _str(item_record.get("id"), "item.id"),
                    _str(item_record.get("source"), "item.source"),
                    copies=(
                        _str(item_record.get("copies"), "item.copies")
                        if item_record.get("copies") is not None
                        else None
                    ),
                )
            )
        dependence_result = assess_dependence(tuple(items), activity)
        observed = dependence_result.relation.value
        abstained = observed == "underspecified"
        expected_revisions = tuple((item.id, item.version) for item in items)
        if (
            tuple(
                zip(
                    dependence_result.items,
                    dependence_result.item_versions,
                    strict=True,
                )
            )
            != expected_revisions
        ):
            failures.append("evidence_revisions")
        if len(dependence_result.dependent) != _int(
            case.expected.get("dependent_count"), "expected.dependent_count"
        ):
            failures.append("dependent_count")
        result_activity = dependence_result.activity
        result_provenance = dependence_result.provenance
    else:
        raise FixtureContractError(f"unsupported evidence operation {case.operation!r}")
    if result_activity != activity.id or result_provenance != activity.provenance:
        failures.append("activity_or_provenance")
    expected = _expected(case)
    return Evaluation(
        case_id=case.case_id,
        module=case.module,
        subgroup=case.subgroup,
        observed=observed,
        expected=expected,
        correct=observed == expected,
        abstained=abstained,
        preservation_failures=tuple(failures),
    )


def _graph(case: FixtureCase) -> tuple[Graph, Mapping[str, Id], Mapping[str, Id]]:
    node_names = tuple(
        _str(item, "node") for item in _tuple(case.inputs.get("nodes"), "nodes")
    )
    node_ids = {
        name: Id(IdKind.NODE, f"benchmark:{case.case_id}:node:{name}")
        for name in node_names
    }
    nodes = tuple(
        Node(
            id=node_ids[name],
            version=Version(2),
            provenance=_provenance(f"benchmark:{case.case_id}:node-source:{name}"),
            timestamp=NOW,
            label=name,
        )
        for name in node_names
    )
    relation = Term(
        id=Id(IdKind.ONTOLOGY_TERM, "benchmark:connects"),
        version=Version(1),
        provenance=_provenance("benchmark:graph:vocabulary"),
        timestamp=NOW,
        label="connects",
    )
    edge_ids: dict[str, Id] = {}
    edges: list[Edge] = []
    for raw_edge in _tuple(case.inputs.get("edges"), "edges"):
        parts = _tuple(raw_edge, "edge")
        if len(parts) != 3:
            raise FixtureContractError("edge must contain id, source, target")
        name, source, target = (_str(part, "edge part") for part in parts)
        edge_ids[name] = Id(IdKind.EDGE, f"benchmark:{case.case_id}:edge:{name}")
        edges.append(
            Edge(
                id=edge_ids[name],
                version=Version(2),
                provenance=_provenance(f"benchmark:{case.case_id}:edge-source:{name}"),
                timestamp=NOW,
                source=node_ids[source],
                target=node_ids[target],
                relation=relation,
            )
        )
    return (
        Graph(
            id=Id(IdKind.GRAPH, f"benchmark:{case.case_id}:graph"),
            version=Version(3),
            provenance=_provenance(f"benchmark:{case.case_id}:graph-source"),
            timestamp=NOW,
            nodes=nodes,
            edges=tuple(edges),
        ),
        node_ids,
        edge_ids,
    )


def evaluate_graph(case: FixtureCase) -> Evaluation:
    graph, node_ids, edge_ids = _graph(case)
    failures: list[str] = []
    if case.operation == "traverse":
        query = Query(
            id=Id(IdKind.QUERY, f"benchmark:{case.case_id}:query"),
            version=Version(4),
            provenance=_provenance(f"benchmark:{case.case_id}:query-source"),
            timestamp=NOW,
            start=node_ids[_str(case.inputs.get("start"), "start")],
            max_depth=_int(case.inputs.get("max_depth"), "max_depth"),
        )
        traversal_activity = TraversalActivity(
            id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:traversal"),
            version=Version(5),
            provenance=_provenance(f"benchmark:{case.case_id}:traversal-activity"),
            timestamp=NOW,
            method="ceg.graph.simple-path-v1",
        )
        traversal_result = traverse(graph, query, traversal_activity)
        observed = f"paths:{len(traversal_result.paths)}"
        if (traversal_result.graph, traversal_result.graph_version) != (
            graph.id,
            graph.version,
        ):
            failures.append("graph_revision")
        if (traversal_result.query, traversal_result.query_version) != (
            query.id,
            query.version,
        ):
            failures.append("query_revision")
        terminal_order = case.expected.get("terminal_order")
        if terminal_order is not None:
            expected_terminals = tuple(
                node_ids[_str(item, "terminal")]
                for item in _tuple(terminal_order, "terminal_order")
            )
            actual_terminals = tuple(
                path.nodes[-1] for path in traversal_result.paths[1:]
            )
            if actual_terminals != expected_terminals:
                failures.append("path_order")
        if any(
            len(set(path.nodes)) != len(path.nodes) for path in traversal_result.paths
        ):
            failures.append("simple_paths")
        result_activity = traversal_result.activity
        result_provenance = traversal_result.provenance
        activity_id = traversal_activity.id
        activity_provenance = traversal_activity.provenance
    elif case.operation == "induce_subgraph":
        selection = tuple(
            node_ids[_str(item, "selection")]
            for item in _tuple(case.inputs.get("selection"), "selection")
        )
        transform_activity = TransformActivity(
            id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:projection"),
            version=Version(5),
            provenance=_provenance(f"benchmark:{case.case_id}:projection-activity"),
            timestamp=NOW,
            method="ceg.graph.induced-subgraph-v1",
        )
        projection_result = induce_subgraph(graph, selection, transform_activity)
        observed = (
            f"projection:{len(projection_result.subgraph.nodes)}:"
            f"{len(projection_result.subgraph.edges)}"
        )
        if (projection_result.graph, projection_result.graph_version) != (
            graph.id,
            graph.version,
        ):
            failures.append("graph_revision")
        expected_order = tuple(
            node_ids[_str(item, "node_order")]
            for item in _tuple(case.expected.get("node_order"), "node_order")
        )
        if projection_result.subgraph.nodes != expected_order:
            failures.append("node_order")
        expected_edges = {
            edge_id
            for edge_id in edge_ids.values()
            if any(
                edge.id == edge_id
                and edge.source in selection
                and edge.target in selection
                for edge in graph.edges
            )
        }
        if set(projection_result.subgraph.edges) != expected_edges:
            failures.append("edge_identity")
        result_activity = projection_result.activity
        result_provenance = projection_result.provenance
        activity_id = transform_activity.id
        activity_provenance = transform_activity.provenance
    else:
        raise FixtureContractError(f"unsupported graph operation {case.operation!r}")
    if result_activity != activity_id or result_provenance != activity_provenance:
        failures.append("activity_or_provenance")
    expected = _expected(case)
    return Evaluation(
        case_id=case.case_id,
        module=case.module,
        subgroup=case.subgroup,
        observed=observed,
        expected=expected,
        correct=observed == expected,
        abstained=False,
        preservation_failures=tuple(failures),
    )


def _retrieval_graph(
    case: FixtureCase,
) -> tuple[Graph, Mapping[str, Node], Mapping[Id, str]]:
    raw_nodes = _tuple(case.inputs.get("nodes"), "nodes")
    nodes_by_name: dict[str, Node] = {}
    names_by_id: dict[Id, str] = {}
    for raw_node in raw_nodes:
        record = _map(raw_node, "retrieval node")
        name = _str(record.get("id"), "node.id")
        node = Node(
            id=Id(IdKind.NODE, f"benchmark:{case.case_id}:node:{name}"),
            version=_version(record.get("node_version")),
            provenance=_provenance(f"benchmark:{case.case_id}:node-source:{name}"),
            timestamp=NOW,
            label=_str(record.get("label"), "node.label"),
            entity=Id(
                IdKind.CLAIM,
                _str(record.get("entity"), "node.entity"),
            ),
            entity_version=_version(record.get("entity_version")),
        )
        if name in nodes_by_name:
            raise FixtureContractError("retrieval node names must be unique")
        nodes_by_name[name] = node
        names_by_id[node.id] = name
    relation = Term(
        id=Id(IdKind.ONTOLOGY_TERM, "benchmark:retrieval:connected"),
        version=Version(1),
        provenance=_provenance("benchmark:retrieval:vocabulary"),
        timestamp=NOW,
        label="connected",
    )
    edges: list[Edge] = []
    for raw_edge in _tuple(case.inputs.get("edges"), "edges"):
        parts = _tuple(raw_edge, "edge")
        if len(parts) != 3:
            raise FixtureContractError("edge must contain id, source, target")
        name, source, target = (_str(part, "edge part") for part in parts)
        try:
            source_node = nodes_by_name[source]
            target_node = nodes_by_name[target]
        except KeyError as exc:
            raise FixtureContractError("retrieval edge names an absent node") from exc
        edges.append(
            Edge(
                id=Id(IdKind.EDGE, f"benchmark:{case.case_id}:edge:{name}"),
                version=Version(2),
                provenance=_provenance(f"benchmark:{case.case_id}:edge-source:{name}"),
                timestamp=NOW,
                source=source_node.id,
                target=target_node.id,
                relation=relation,
            )
        )
    return (
        Graph(
            id=Id(IdKind.GRAPH, f"benchmark:{case.case_id}:graph"),
            version=_version(case.inputs.get("graph_version")),
            provenance=_provenance(f"benchmark:{case.case_id}:graph-source"),
            timestamp=NOW,
            nodes=tuple(nodes_by_name.values()),
            edges=tuple(edges),
        ),
        nodes_by_name,
        names_by_id,
    )


def evaluate_retrieval(case: FixtureCase) -> Evaluation:
    if case.operation != "retrieve":
        raise FixtureContractError(
            f"unsupported retrieval operation {case.operation!r}"
        )
    graph, nodes_by_name, names_by_id = _retrieval_graph(case)
    query = RetrievalQuery(
        id=Id(IdKind.QUERY, f"benchmark:{case.case_id}:query"),
        version=_version(case.inputs.get("query_version")),
        provenance=_provenance(f"benchmark:{case.case_id}:query-source"),
        timestamp=NOW,
        terms=tuple(
            _str(term, "query term")
            for term in _tuple(case.inputs.get("terms"), "terms")
        ),
        max_candidates=_int(case.inputs.get("max_candidates"), "max_candidates"),
    )
    activity = RetrievalActivity(
        id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:retrieval"),
        version=Version(8),
        provenance=_provenance(f"benchmark:{case.case_id}:retrieval-activity"),
        timestamp=NOW,
        method="ceg.retrieval.lexical-recall-v1",
    )
    expected = _expected(case)
    try:
        ranking = retrieve_candidates(graph, query, activity)
    except ResourceLimitError:
        return Evaluation(
            case_id=case.case_id,
            module=case.module,
            subgroup=case.subgroup,
            observed="resource_limit",
            expected=expected,
            correct=expected == "resource_limit",
            abstained=False,
            preservation_failures=(),
        )

    replay = retrieve_candidates(graph, query, activity)
    failures: list[str] = []
    if (ranking.graph, ranking.graph_version, ranking.graph_provenance) != (
        graph.id,
        graph.version,
        graph.provenance,
    ):
        failures.append("graph_revision")
    if (ranking.query, ranking.query_version) != (query.id, query.version):
        failures.append("query_revision")
    if (ranking.index.graph, ranking.index.graph_version) != (
        graph.id,
        graph.version,
    ):
        failures.append("index_revision")
    if ranking.activity != activity.id or ranking.provenance != activity.provenance:
        failures.append("activity_or_provenance")
    if ranking != replay:
        failures.append("deterministic_replay")
    for candidate in ranking.candidates:
        node = graph.node_by_id(candidate.node)
        if node is None or candidate.node_version != node.version:
            failures.append("node_revision")
            continue
        original = nodes_by_name[names_by_id[node.id]]
        if (
            candidate.node_provenance,
            candidate.entity,
            candidate.entity_version,
        ) != (
            node.provenance,
            original.entity,
            original.entity_version,
        ):
            failures.append("entity_revision")
        if (
            candidate.version != ranking.version
            or candidate.provenance != ranking.provenance
        ):
            failures.append("candidate_envelope")
    if ranking.candidate_limit != query.max_candidates:
        failures.append("candidate_limit")

    relevant = tuple(
        _str(name, "expected relevant")
        for name in _tuple(case.expected.get("relevant"), "expected.relevant")
    )
    expected_retrieved = tuple(
        _str(name, "expected retrieved")
        for name in _tuple(case.expected.get("retrieved"), "expected.retrieved")
    )
    retrieved = tuple(names_by_id[candidate.node] for candidate in ranking.candidates)
    relevant_set = set(relevant)
    recall = (
        len(relevant_set.intersection(retrieved)) / len(relevant_set)
        if relevant_set
        else None
    )
    expected_recall = _float_or_none(
        case.expected.get("recall_at_k"), "expected.recall_at_k"
    )
    expected_scores = tuple(
        float(score) for score in _tuple(case.expected.get("scores"), "expected.scores")
    )
    if not ranking.candidates and not relevant:
        observed = "empty"
    elif recall is None:
        observed = "unjudged"
    else:
        observed = f"recall:{recall:.6f}"
    metric_matches = (
        recall is None
        and expected_recall is None
        or recall is not None
        and expected_recall is not None
        and abs(recall - expected_recall) < 1e-12
    )
    scores_match = len(expected_scores) == len(ranking.candidates) and all(
        abs(candidate.score - expected_score) < 1e-12
        for candidate, expected_score in zip(
            ranking.candidates, expected_scores, strict=True
        )
    )
    correct = (
        observed == expected
        and retrieved == expected_retrieved
        and metric_matches
        and scores_match
    )
    return Evaluation(
        case_id=case.case_id,
        module=case.module,
        subgroup=case.subgroup,
        observed=observed,
        expected=expected,
        correct=correct,
        abstained=not ranking.candidates,
        preservation_failures=tuple(dict.fromkeys(failures)),
        recall_at_k=recall,
        relevant_count=len(relevant),
        retrieved_count=len(retrieved),
    )


def _novelty_candidate(case: FixtureCase, role: str, raw: object) -> NoveltyCandidate:
    record = _map(raw, f"{role} novelty candidate")
    return NoveltyCandidate(
        id=Id(IdKind.CLAIM, _str(record.get("id"), f"{role}.id")),
        version=_version(record.get("schema_version")),
        provenance=_provenance(f"benchmark:{case.case_id}:{role}:candidate"),
        timestamp=NOW,
        claim_version=_version(record.get("claim_version")),
        proposition=_str(record.get("proposition"), f"{role}.proposition"),
        context=_context(case.case_id, f"{role}", record.get("context")),
    )


def _evaluate_selected_novelty(case: FixtureCase) -> Evaluation:
    graph, _, names_by_id = _retrieval_graph(case)
    query = RetrievalQuery(
        id=Id(IdKind.QUERY, f"benchmark:{case.case_id}:prior-query"),
        version=_version(case.inputs.get("query_version")),
        provenance=_provenance(f"benchmark:{case.case_id}:prior-query-source"),
        timestamp=NOW,
        terms=tuple(
            _str(term, "query term")
            for term in _tuple(case.inputs.get("terms"), "terms")
        ),
        max_candidates=_int(case.inputs.get("max_candidates"), "max_candidates"),
    )
    retrieval_activity = RetrievalActivity(
        id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:prior-retrieval"),
        version=Version(8),
        provenance=_provenance(f"benchmark:{case.case_id}:prior-retrieval-activity"),
        timestamp=NOW,
        method="ceg.retrieval.lexical-recall-v1",
    )
    ranking = retrieve_candidates(graph, query, retrieval_activity)
    candidate = _novelty_candidate(case, "candidate", case.inputs.get("candidate"))
    priors = tuple(
        _novelty_candidate(case, f"prior-{index}", raw)
        for index, raw in enumerate(_tuple(case.inputs.get("priors"), "novelty.priors"))
    )
    selection_activity = PriorSelectionActivity(
        id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:prior-selection"),
        version=Version(9),
        provenance=_provenance(f"benchmark:{case.case_id}:prior-selection-activity"),
        timestamp=NOW,
        method="ceg.novelty.resolve-retrieval-v1",
    )
    selection = select_priors(
        ranking,
        query,
        retrieval_activity,
        priors,
        (),
        selection_activity,
    )
    activity = NoveltyActivity(
        id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:novelty"),
        version=_version(case.inputs.get("method_version")),
        provenance=_provenance(f"benchmark:{case.case_id}:novelty-activity"),
        timestamp=NOW,
        method="ceg.novelty.exact-context-v1",
        context_provenance=_provenance(
            f"benchmark:{case.case_id}:novelty-context-activity"
        ),
    )
    assessment = assess_selected_novelty(candidate, selection, activity)
    replay_selection = select_priors(
        ranking,
        query,
        retrieval_activity,
        priors,
        (),
        selection_activity,
    )
    replay = assess_selected_novelty(candidate, replay_selection, activity)

    failures: list[str] = []
    if replay != assessment or replay_selection != selection:
        failures.append("determinism")
    if assessment.prior_selection != selection:
        failures.append("prior_selection")
    if (selection.ranking.graph, selection.ranking.graph_version) != (
        graph.id,
        graph.version,
    ) or selection.ranking.graph_provenance != graph.provenance:
        failures.append("graph_revision")
    if selection.query != query:
        failures.append("query_revision")
    if selection.retrieval_activity != retrieval_activity:
        failures.append("retrieval_activity")
    if selection.ranking.index.graph_version != graph.version:
        failures.append("index_revision")
    for resolution in selection.resolved:
        node = graph.node_by_id(resolution.retrieval.node)
        if node is None or (
            resolution.retrieval.node_version,
            resolution.retrieval.node_provenance,
            resolution.retrieval.entity,
            resolution.retrieval.entity_version,
        ) != (
            node.version,
            node.provenance,
            resolution.prior.id,
            resolution.prior.claim_version,
        ):
            failures.append("resolved_revision")

    expected_coverage = SelectionCoverage(
        _str(case.expected.get("coverage"), "expected.coverage")
    )
    if selection.coverage is not expected_coverage:
        failures.append("coverage")
    retrieved = tuple(names_by_id[item.node] for item in ranking.candidates)
    relevant = tuple(
        _str(name, "expected relevant")
        for name in _tuple(case.expected.get("relevant"), "expected.relevant")
    )
    relevant_set = set(relevant)
    recall = (
        len(relevant_set.intersection(retrieved)) / len(relevant_set)
        if relevant_set
        else None
    )
    expected_retrieved = tuple(
        _str(name, "expected retrieved")
        for name in _tuple(case.expected.get("retrieved"), "expected.retrieved")
    )
    expected = _expected(case)
    observed = assessment.classification.value
    return Evaluation(
        case_id=case.case_id,
        module=case.module,
        subgroup=case.subgroup,
        observed=observed,
        expected=expected,
        correct=observed == expected and retrieved == expected_retrieved,
        abstained=observed == "abstain",
        preservation_failures=tuple(dict.fromkeys(failures)),
        recall_at_k=recall,
        relevant_count=len(relevant),
        retrieved_count=len(retrieved),
        reference_label=case.expected.get("reference_class"),  # type: ignore[arg-type]
        reference_correct=(
            observed == case.expected.get("reference_class")
            if case.expected.get("reference_class") is not None
            else None
        ),
        resolved=observed != "abstain",
    )


def evaluate_novelty(case: FixtureCase) -> Evaluation:
    if case.operation == "assess_selected_novelty":
        return _evaluate_selected_novelty(case)
    if case.operation != "assess_novelty":
        raise FixtureContractError(f"unsupported novelty operation {case.operation!r}")
    candidate = _novelty_candidate(case, "candidate", case.inputs.get("candidate"))
    raw_priors = _tuple(case.inputs.get("priors"), "novelty.priors")
    priors = tuple(
        _novelty_candidate(case, f"prior-{index}", raw)
        for index, raw in enumerate(raw_priors)
    )
    prior_count = _int(case.inputs.get("prior_count", len(priors)), "prior_count")
    if prior_count < len(priors) or (prior_count and not priors):
        raise FixtureContractError(
            "prior_count cannot be represented by fixture priors"
        )
    if prior_count > len(priors):
        priors = priors + (priors[-1],) * (prior_count - len(priors))
    activity = NoveltyActivity(
        id=Id(IdKind.ACTIVITY, f"benchmark:{case.case_id}:novelty"),
        version=_version(case.inputs.get("method_version")),
        provenance=_provenance(f"benchmark:{case.case_id}:novelty-activity"),
        timestamp=NOW,
        method="ceg.novelty.exact-context-v1",
        context_provenance=_provenance(
            f"benchmark:{case.case_id}:novelty-context-activity"
        ),
    )
    expected = _expected(case)
    try:
        assessment = assess_novelty(candidate, priors, activity)
    except ResourceLimitError:
        observed = "resource_limit"
        return Evaluation(
            case_id=case.case_id,
            module=case.module,
            subgroup=case.subgroup,
            observed=observed,
            expected=expected,
            correct=observed == expected,
            abstained=False,
            preservation_failures=(),
        )

    replay = assess_novelty(candidate, priors, activity)
    failures: list[str] = []
    if replay != assessment:
        failures.append("determinism")
    if (assessment.candidate, assessment.candidate_version) != (
        candidate.id,
        candidate.claim_version,
    ):
        failures.append("candidate_revision")
    if tuple(zip(assessment.priors, assessment.prior_versions, strict=True)) != tuple(
        (prior.id, prior.claim_version) for prior in priors
    ):
        failures.append("prior_revisions")
    if (
        assessment.activity != activity.id
        or assessment.provenance != activity.provenance
        or assessment.version != activity.version
    ):
        failures.append("activity_or_provenance")
    for comparison, prior in zip(assessment.comparisons, priors, strict=True):
        if (
            comparison.candidate_context != candidate.context.id
            or comparison.candidate_context_version != candidate.context.version
            or comparison.prior_context != prior.context.id
            or comparison.prior_context_version != prior.context.version
        ):
            failures.append("context_revisions")
        if (
            comparison.context_comparison.provenance != activity.context_provenance
            or comparison.context_comparison.activity == assessment.activity
        ):
            failures.append("context_activity_provenance")
    observed = assessment.classification.value
    reference = case.expected.get("reference_class")
    if reference is not None and not isinstance(reference, str):
        raise FixtureContractError("expected.reference_class must be a string or null")
    return Evaluation(
        case_id=case.case_id,
        module=case.module,
        subgroup=case.subgroup,
        observed=observed,
        expected=expected,
        correct=observed == expected,
        abstained=observed == "abstain",
        preservation_failures=tuple(dict.fromkeys(failures)),
        reference_label=reference,
        reference_correct=(observed == reference if reference is not None else None),
        resolved=observed != "abstain",
    )


EVALUATORS: Mapping[str, Callable[[FixtureCase], Evaluation]] = {
    "context": evaluate_context,
    "evidence": evaluate_evidence,
    "graph": evaluate_graph,
    "models": evaluate_models,
    "novelty": evaluate_novelty,
    "retrieval": evaluate_retrieval,
}


def evaluate(case: FixtureCase) -> Evaluation:
    """Evaluate one case through its module's public contract."""

    try:
        evaluator = EVALUATORS[case.module]
    except KeyError as exc:
        raise FixtureContractError(f"unsupported module {case.module!r}") from exc
    return evaluator(case)
