"""Contracts spanning all currently implemented CEG modules."""

from datetime import datetime, timezone

from context import ComparisonActivity, Context, Definition, Dimension, compare_contexts
from core import Id, IdKind, ProvenanceRef, Version
from evidence import (
    Evidence,
    EvidenceActivity,
    EvidenceDirection,
    Observation,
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
    ApproximationRelation,
    Assumption,
    Model,
    Prediction,
    ValidityDomain,
    assess_approximation,
)
from ontology import (
    Constraint,
    Property,
    PropertyValues,
    Shape,
    Term,
    ValidationActivity,
    ValidationOutcome,
    ValidationSubject,
    validate_shape,
)
from provenance import (
    Activity,
    ActivityRevisionRef,
    Derivation,
    EntityRevisionRef,
    InMemoryLineageStore,
    ProvenanceAnchor,
    ProvenanceEntity,
)
from storage import (
    BlobRef,
    Event,
    InMemoryRepositoryAdapter,
    Principal,
    Record,
    RoleAuthorizationPolicy,
    SQLiteRepositoryAdapter,
    StorageAction,
)

NOW = datetime(2026, 8, 15, tzinfo=timezone.utc)


def provenance_ref(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def anchor(value: str, parent: str | None = None) -> ProvenanceAnchor:
    return ProvenanceAnchor(
        id=Id(IdKind.PROVENANCE, value),
        version=Version(1),
        label=value,
        parent=provenance_ref(parent) if parent else None,
        timestamp=NOW,
    )


def vocabulary_property(value: str) -> Property:
    return Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, value),
        version=Version(2),
        provenance=provenance_ref("vocabulary"),
        timestamp=NOW,
        label=value,
    )


def test_context_and_resolvable_lineage_survive_validation_boundary():
    lineage = InMemoryLineageStore()
    lineage.append_anchor(anchor("root"))
    for value in (
        "vocabulary",
        "context-source",
        "person-source",
        "shape-source",
        "validation-event",
    ):
        lineage.append_anchor(anchor(value, "root"))

    jurisdiction = vocabulary_property("jurisdiction")
    context = Context(
        id=Id(IdKind.CONTEXT, "adult-us-2026"),
        version=Version(4),
        provenance=provenance_ref("context-source"),
        timestamp=NOW,
        dimensions=(Dimension(jurisdiction, "US"),),
    )
    age = vocabulary_property("age")
    subject = ValidationSubject(
        id=Id(IdKind.ENTITY, "person-42"),
        version=Version(3),
        provenance=provenance_ref("person-source"),
        timestamp=NOW,
        context=context.id,
        properties=(PropertyValues(age.id, (42,)),),
    )
    shape = Shape(
        id=Id(IdKind.ONTOLOGY_SHAPE, "adult-shape"),
        version=Version(2),
        provenance=provenance_ref("shape-source"),
        timestamp=NOW,
        label="adult",
        constraints=(Constraint(age.id, min_count=1, datatype="integer"),),
    )
    activity = ValidationActivity(
        id=Id(IdKind.ACTIVITY, "validate-person-42"),
        version=Version(5),
        provenance=provenance_ref("validation-event"),
        timestamp=NOW,
        method="ceg.ontology.shape",
    )

    stored_subject = lineage.append_entity(
        ProvenanceEntity(
            id=subject.id,
            version=subject.version,
            provenance=subject.provenance,
            timestamp=subject.timestamp,
            label="validation subject",
        )
    )
    stored_activity = lineage.append_activity(
        Activity(
            id=activity.id,
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            label=activity.method,
        )
    )

    result = validate_shape(shape, subject, activity)

    assert result.id.kind is IdKind.RESULT
    assert result.outcome is ValidationOutcome.PASS
    assert result.subject == stored_subject.id
    assert result.activity == stored_activity.id
    assert result.context == context.id
    assert result.subject_version == subject.version
    assert lineage.latest_anchor(result.provenance.record) is not None


def test_context_uses_ontology_identity_and_provenance_activity_identity():
    place = vocabulary_property("place")
    place_term = Term(
        id=Id(IdKind.ONTOLOGY_TERM, "place"),
        version=Version(2),
        provenance=provenance_ref("vocabulary"),
        label="place",
    )
    definition = Definition(place_term, "geographic applicability")
    left = Context(
        id=Id(IdKind.CONTEXT, "left"),
        version=Version(1),
        provenance=provenance_ref("left-context"),
        dimensions=(Dimension(place, "A", definition),),
    )
    right = Context(
        id=Id(IdKind.CONTEXT, "right"),
        version=Version(1),
        provenance=provenance_ref("right-context"),
        dimensions=(Dimension(place, "B", definition),),
    )
    activity = ComparisonActivity(
        id=Id(IdKind.ACTIVITY, "compare-contexts"),
        version=Version(1),
        provenance=provenance_ref("comparison-event"),
        method="ceg.context.equal",
    )

    result = compare_contexts(left, right, activity)

    assert result.id.kind is IdKind.RESULT
    assert result.activity.kind is IdKind.ACTIVITY
    assert result.mismatched == (place.id,)
    assert result.left_version == left.version
    assert result.right_version == right.version


def test_evidence_and_models_preserve_upstream_versions_context_and_provenance():
    lineage = InMemoryLineageStore()
    lineage.append_anchor(anchor("root"))
    anchor_names = (
        "vocabulary",
        "context-source",
        "observation-source",
        "evidence-source",
        "evidence-assessment",
        "assumption-source",
        "narrow-model-source",
        "broad-model-source",
        "model-assessment",
    )
    for value in anchor_names:
        lineage.append_anchor(anchor(value, "root"))

    regime_property = vocabulary_property("regime")
    regime_term = Term(
        id=Id(IdKind.ONTOLOGY_TERM, "weak-field"),
        version=Version(2),
        provenance=provenance_ref("vocabulary"),
        timestamp=NOW,
        label="weak field",
    )
    scope = Context(
        id=Id(IdKind.CONTEXT, "weak-field-low-speed"),
        version=Version(4),
        provenance=provenance_ref("context-source"),
        timestamp=NOW,
        dimensions=(Dimension(regime_property, "v/c < 0.01"),),
    )

    observation = Observation(
        id=Id(IdKind.OBSERVATION, "orbit-observation"),
        version=Version(2),
        provenance=provenance_ref("observation-source"),
        timestamp=NOW,
        artifact=Id(IdKind.SOURCE, "observatory-record"),
        label="recorded orbit",
    )
    evidence = Evidence(
        id=Id(IdKind.EVIDENCE, "orbit-evidence"),
        version=Version(3),
        provenance=provenance_ref("evidence-source"),
        timestamp=NOW,
        observation=observation.id,
        observation_version=observation.version,
        claim=Id(IdKind.CLAIM, "orbit-claim"),
        link=SourceLink(
            item=Id(IdKind.EVIDENCE, "orbit-evidence"),
            source=Id(IdKind.SOURCE, "observatory"),
        ),
        direction=EvidenceDirection.SUPPORT,
        label="orbital measurements",
    )
    evidence_activity = EvidenceActivity(
        id=Id(IdKind.ACTIVITY, "assess-orbit-evidence"),
        version=Version(5),
        provenance=provenance_ref("evidence-assessment"),
        timestamp=NOW,
        method="ceg.evidence.declared-bearing",
    )
    evidence_result = assess_evidence(evidence, evidence_activity)
    dependence_result = assess_dependence((evidence,), evidence_activity)

    assumption = Assumption(
        id=Id(IdKind.ASSUMPTION, "weak-field-assumption"),
        version=Version(2),
        provenance=provenance_ref("assumption-source"),
        timestamp=NOW,
        text="the field is weak",
        term=regime_term,
    )
    broad = Model(
        id=Id(IdKind.MODEL, "relativity"),
        version=Version(3),
        provenance=provenance_ref("broad-model-source"),
        timestamp=NOW,
        assumptions=(),
        parameters=("metric",),
        predictions=(),
    )
    domain = ValidityDomain("weak-field low-speed regime", context=scope)
    narrow = Model(
        id=Id(IdKind.MODEL, "newtonian"),
        version=Version(6),
        provenance=provenance_ref("narrow-model-source"),
        timestamp=NOW,
        assumptions=(assumption,),
        parameters=("mass", "force"),
        predictions=(Prediction("orbit", context=scope),),
        validity=domain,
        approximations=(
            Approximation(
                broader=broad.id,
                broader_version=broad.version,
                validity=domain,
            ),
        ),
    )
    model_activity = ApproximationActivity(
        id=Id(IdKind.ACTIVITY, "assess-model-approximation"),
        version=Version(4),
        provenance=provenance_ref("model-assessment"),
        timestamp=NOW,
        method="ceg.models.declared-approximation",
    )
    model_result = assess_approximation(narrow, broad, model_activity)

    assert evidence_result.evidence == evidence.id
    assert evidence_result.evidence_version == evidence.version
    assert evidence.observation_version == observation.version
    assert dependence_result.items == (evidence.id,)
    assert dependence_result.item_versions == (evidence.version,)
    assert model_result.relation is ApproximationRelation.APPROXIMATES
    assert model_result.narrow_version == narrow.version
    assert model_result.broad_version == broad.version
    assert model_result.validity[0].context is scope
    assert narrow.predictions[0].context is scope
    assert narrow.assumptions[0].term is regime_term

    for record in (
        regime_property,
        regime_term,
        scope,
        observation,
        evidence,
        evidence_result,
        assumption,
        narrow,
        broad,
        model_result,
    ):
        assert lineage.latest_anchor(record.provenance.record) is not None


def test_provenance_history_pins_ontology_activity_and_entity_revisions():
    lineage = InMemoryLineageStore()
    lineage.append_anchor(anchor("root"))
    lineage.append_anchor(anchor("subject-source", "root"))
    lineage.append_anchor(anchor("activity-source", "root"))

    subject_id = Id(IdKind.ENTITY, "versioned-subject")
    subject_v1 = lineage.append_entity(
        ProvenanceEntity(
            id=subject_id,
            version=Version(1),
            provenance=provenance_ref("subject-source"),
            label="subject v1",
            timestamp=NOW,
        )
    )
    subject_v2 = lineage.append_entity(
        ProvenanceEntity(
            id=subject_id,
            version=Version(2),
            provenance=provenance_ref("subject-source"),
            label="subject v2",
            timestamp=NOW,
        )
    )
    source = lineage.append_entity(
        ProvenanceEntity(
            id=Id(IdKind.ENTITY, "source-record"),
            version=Version(1),
            provenance=provenance_ref("subject-source"),
            label="source",
            timestamp=NOW,
        )
    )

    activity_id = Id(IdKind.ACTIVITY, "validate-versioned-subject")
    ontology_activity_v1 = ValidationActivity(
        id=activity_id,
        version=Version(1),
        provenance=provenance_ref("activity-source"),
        method="ceg.ontology.shape.v1",
        timestamp=NOW,
    )
    ontology_activity_v2 = ValidationActivity(
        id=activity_id,
        version=Version(2),
        provenance=provenance_ref("activity-source"),
        method="ceg.ontology.shape.v2",
        timestamp=NOW,
    )
    lineage.append_activity(
        Activity(
            id=activity_id,
            version=ontology_activity_v1.version,
            provenance=ontology_activity_v1.provenance,
            label=ontology_activity_v1.method,
            timestamp=NOW,
        )
    )
    lineage.append_activity(
        Activity(
            id=activity_id,
            version=ontology_activity_v2.version,
            provenance=ontology_activity_v2.provenance,
            label=ontology_activity_v2.method,
            timestamp=NOW,
        )
    )

    derivation = lineage.append_derivation(
        Derivation(
            id=Id(IdKind.DERIVATION, "subject-import"),
            version=Version(1),
            provenance=provenance_ref("activity-source"),
            derived=EntityRevisionRef(subject_v1.id, subject_v1.version),
            used=EntityRevisionRef(source.id, source.version),
            activity=ActivityRevisionRef(activity_id, ontology_activity_v1.version),
            timestamp=NOW,
        )
    )

    assert lineage.entity(subject_id, Version(1)) is subject_v1
    assert lineage.latest_entity(subject_id) is subject_v2
    assert lineage.entity_history(subject_id) == (subject_v1, subject_v2)
    assert derivation.derived.version == Version(1)
    assert derivation.activity == ActivityRevisionRef(activity_id, Version(1))
    assert lineage.derivations(derivation.derived) == (derivation,)


def test_graph_and_storage_preserve_completed_module_revisions_and_lineage(tmp_path):
    lineage = InMemoryLineageStore()
    lineage.append_anchor(anchor("root"))
    for value in (
        "vocabulary",
        "context-source",
        "evidence-source",
        "model-source",
        "graph-source",
        "query-source",
        "graph-activity",
        "lineage-source",
    ):
        lineage.append_anchor(anchor(value, "root"))

    regime = vocabulary_property("graph-regime")
    relation = Term(
        id=Id(IdKind.ONTOLOGY_TERM, "supports"),
        version=Version(3),
        provenance=provenance_ref("vocabulary"),
        timestamp=NOW,
        label="supports",
    )
    scope = Context(
        id=Id(IdKind.CONTEXT, "graph-context"),
        version=Version(2),
        provenance=provenance_ref("context-source"),
        timestamp=NOW,
        dimensions=(Dimension(regime, "bounded"),),
    )
    observation = Observation(
        id=Id(IdKind.OBSERVATION, "graph-observation"),
        version=Version(4),
        provenance=provenance_ref("evidence-source"),
        timestamp=NOW,
        artifact=Id(IdKind.SOURCE, "graph-artifact"),
        label="graph observation",
    )
    evidence = Evidence(
        id=Id(IdKind.EVIDENCE, "graph-evidence"),
        version=Version(5),
        provenance=provenance_ref("evidence-source"),
        timestamp=NOW,
        observation=observation.id,
        observation_version=observation.version,
        claim=Id(IdKind.CLAIM, "graph-claim"),
        link=SourceLink(
            item=Id(IdKind.EVIDENCE, "graph-evidence"),
            source=Id(IdKind.SOURCE, "graph-source-record"),
        ),
        direction=EvidenceDirection.SUPPORT,
        label="graph evidence",
    )
    model = Model(
        id=Id(IdKind.MODEL, "graph-model"),
        version=Version(6),
        provenance=provenance_ref("model-source"),
        timestamp=NOW,
        assumptions=(),
        parameters=(),
        predictions=(Prediction("bounded prediction", context=scope),),
    )

    lineage_input = lineage.append_entity(
        ProvenanceEntity(
            id=Id(IdKind.ENTITY, "lineage-input"),
            version=Version(1),
            provenance=provenance_ref("lineage-source"),
            timestamp=NOW,
            label="lineage input",
        )
    )
    lineage_output = lineage.append_entity(
        ProvenanceEntity(
            id=Id(IdKind.ENTITY, "lineage-output"),
            version=Version(2),
            provenance=provenance_ref("lineage-source"),
            timestamp=NOW,
            label="lineage output",
        )
    )
    lineage_activity = lineage.append_activity(
        Activity(
            id=Id(IdKind.ACTIVITY, "derive-graph-edge"),
            version=Version(3),
            provenance=provenance_ref("lineage-source"),
            timestamp=NOW,
            label="derive graph edge",
        )
    )
    edge_derivation = lineage.append_derivation(
        Derivation(
            id=Id(IdKind.DERIVATION, "graph-edge-derivation"),
            version=Version(4),
            provenance=provenance_ref("lineage-source"),
            timestamp=NOW,
            derived=EntityRevisionRef(lineage_output.id, lineage_output.version),
            used=EntityRevisionRef(lineage_input.id, lineage_input.version),
            activity=ActivityRevisionRef(lineage_activity.id, lineage_activity.version),
        )
    )

    evidence_node = Node(
        id=Id(IdKind.NODE, "evidence-node"),
        version=Version(1),
        provenance=provenance_ref("graph-source"),
        timestamp=NOW,
        label="evidence",
        entity=evidence.id,
        entity_version=evidence.version,
    )
    model_node = Node(
        id=Id(IdKind.NODE, "model-node"),
        version=Version(1),
        provenance=provenance_ref("graph-source"),
        timestamp=NOW,
        label="model",
        entity=model.id,
        entity_version=model.version,
    )
    edge = Edge(
        id=Id(IdKind.EDGE, "evidence-supports-model"),
        version=Version(2),
        provenance=provenance_ref("graph-source"),
        timestamp=NOW,
        source=evidence_node.id,
        target=model_node.id,
        relation=relation,
        derivation=edge_derivation.id,
        derivation_version=edge_derivation.version,
    )
    graph = Graph(
        id=Id(IdKind.GRAPH, "completed-modules"),
        version=Version(7),
        provenance=provenance_ref("graph-source"),
        timestamp=NOW,
        nodes=(evidence_node, model_node),
        edges=(edge,),
    )
    query = Query(
        id=Id(IdKind.QUERY, "completed-modules-query"),
        version=Version(2),
        provenance=provenance_ref("query-source"),
        timestamp=NOW,
        start=evidence_node.id,
        max_depth=1,
    )
    traversal_activity = TraversalActivity(
        id=Id(IdKind.ACTIVITY, "traverse-completed-modules"),
        version=Version(3),
        provenance=provenance_ref("graph-activity"),
        timestamp=NOW,
        method="ceg.graph.simple",
    )
    traversal = traverse(graph, query, traversal_activity)
    projection = induce_subgraph(
        graph,
        (model_node.id, evidence_node.id),
        TransformActivity(
            id=Id(IdKind.ACTIVITY, "project-completed-modules"),
            version=Version(3),
            provenance=provenance_ref("graph-activity"),
            timestamp=NOW,
            method="ceg.graph.induced",
        ),
    )

    assert evidence_node.entity_version == evidence.version
    assert model_node.entity_version == model.version
    assert model.predictions[0].context is scope
    assert edge.relation is relation
    assert edge.derivation == edge_derivation.id
    assert edge.derivation_version == edge_derivation.version
    assert traversal.graph_version == graph.version
    assert traversal.query_version == query.version
    assert traversal.paths[-1].nodes == (evidence_node.id, model_node.id)
    assert projection.subgraph.nodes == (evidence_node.id, model_node.id)
    assert projection.subgraph.edges == (edge.id,)
    for record in (regime, relation, scope, observation, evidence, model, graph):
        assert lineage.latest_anchor(record.provenance.record) is not None

    repository = InMemoryRepositoryAdapter()
    domain_values = (
        regime,
        relation,
        scope,
        observation,
        evidence,
        model,
        graph,
        traversal,
        projection,
    )
    stored = tuple(
        repository.append_record(
            Record(
                id=value.id,
                version=value.version,
                provenance=value.provenance,
                timestamp=value.timestamp,
                payload=value,
            )
        )
        for value in domain_values
    )
    event = repository.append_event(
        Event(
            id=Id(IdKind.EVENT, "completed-modules-persisted"),
            version=Version(1),
            provenance=provenance_ref("graph-activity"),
            timestamp=NOW,
            kind="snapshot-inputs-persisted",
            payload=((graph.id, graph.version),),
        )
    )
    blob = repository.put_blob(
        BlobRef(
            id=Id(IdKind.SOURCE, "completed-modules-artifact"),
            algorithm="sha256",
            digest="ab" * 32,
            size=64,
            provenance=provenance_ref("evidence-source"),
            timestamp=NOW,
            content_type="application/octet-stream",
            rights="test-fixture",
        )
    )
    snapshot = repository.create_snapshot(
        id=Id(IdKind.SNAPSHOT, "completed-modules-snapshot"),
        version=Version(1),
        provenance=provenance_ref("graph-activity"),
        timestamp=NOW,
    )

    assert repository.record(graph.id, graph.version).payload is graph
    assert repository.latest_record(evidence.id).payload is evidence
    assert repository.record_history(model.id) == (stored[5],)
    assert repository.latest_event(event.id) is event
    assert repository.blob(blob.id) is blob
    assert repository.latest_snapshot(snapshot.id) is snapshot
    assert snapshot.records == repository.records()
    assert snapshot.events == (event,)
    assert snapshot.blobs == (blob,)
    assert len(snapshot.digest) == 64

    # The durable boundary uses a safe structural manifest rather than unsafe
    # implicit reconstruction of arbitrary downstream domain classes.
    durable_path = tmp_path / "completed-modules.db"
    grants = RoleAuthorizationPolicy({"integration": frozenset(StorageAction)})
    principal = Principal("integration-test", ("integration",))
    manifest = tuple(
        (value.id, value.version, value.provenance) for value in domain_values
    )
    manifest_record = Record(
        id=Id(IdKind.RESULT, "completed-module-manifest"),
        version=Version(1),
        provenance=provenance_ref("graph-activity"),
        timestamp=NOW,
        payload=manifest,
    )
    with SQLiteRepositoryAdapter(
        durable_path, principal=principal, authorization=grants
    ) as durable:
        durable.append_record(manifest_record)
        durable_snapshot = durable.create_snapshot(
            Id(IdKind.SNAPSHOT, "durable-completed-modules"),
            Version(1),
            provenance_ref("graph-activity"),
            NOW,
        )

    with SQLiteRepositoryAdapter(
        durable_path, principal=principal, authorization=grants
    ) as durable:
        restored = durable.record(manifest_record.id, manifest_record.version)
        assert restored == manifest_record
        assert restored is not None
        assert restored.payload == manifest
        restored_snapshot = durable.snapshot(
            durable_snapshot.id, durable_snapshot.version
        )
        assert restored_snapshot is not None
        assert restored_snapshot.records == (manifest_record,)
