"""Contracts spanning all currently implemented CEG modules."""

from datetime import datetime, timezone

from argumentation import (
    Argument,
    ArgumentationActivity,
    ExtensionSemantics,
    SemanticsProfile,
    grounded_extension,
)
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
from novelty import (
    Candidate as NoveltyCandidate,
)
from novelty import (
    NoveltyActivity,
    NoveltyClass,
    assess_novelty,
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
from probabilistic import (
    BeliefModel,
    Distribution,
    EvidenceLikelihood,
    ProbabilityActivity,
    update_belief,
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
from reasoning import (
    CompositeStatus,
    MethodKind,
    ReasoningActivity,
    ReasoningRequest,
    compose,
    record_method_result,
)
from retrieval import (
    Query as RetrievalQuery,
)
from retrieval import (
    RetrievalActivity,
)
from retrieval import (
    retrieve as retrieve_candidates,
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
from symbolic import (
    Literal,
    LogicKind,
    LogicProfile,
    SymbolicActivity,
    TheoryInput,
    infer,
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
        context_version=context.version,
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
    assert result.context_version == context.version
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


def test_reasoning_losslessly_composes_upstream_revisions_and_persists_result():
    claim = Id(IdKind.CLAIM, "reasoning-claim")
    claim_version = Version(4)
    scope = Context(
        id=Id(IdKind.CONTEXT, "reasoning-scope"),
        version=Version(2),
        provenance=provenance_ref("reasoning-context-source"),
        timestamp=NOW,
        dimensions=(Dimension(vocabulary_property("reasoning-regime"), "bounded"),),
    )
    model = Model(
        id=Id(IdKind.MODEL, "reasoning-model"),
        version=Version(3),
        provenance=provenance_ref("reasoning-model-source"),
        timestamp=NOW,
        assumptions=(),
        parameters=(),
        predictions=(Prediction("target", target=claim, context=scope),),
    )
    input_graph = Graph(
        id=Id(IdKind.GRAPH, "reasoning-graph"),
        version=Version(5),
        provenance=provenance_ref("reasoning-graph-source"),
        timestamp=NOW,
    )

    symbolic_result = infer(
        TheoryInput(
            id=Id(IdKind.QUERY, "reasoning-theory"),
            version=Version(6),
            provenance=provenance_ref("reasoning-theory-source"),
            timestamp=NOW,
            claim=claim,
            claim_version=claim_version,
            target=Literal("target"),
            facts=(Literal("target"),),
            rules=(),
            graph=input_graph,
            context=scope,
            models=(model,),
        ),
        LogicProfile(
            id=Id(IdKind.MODEL, "reasoning-logic-profile"),
            version=Version(1),
            provenance=provenance_ref("reasoning-logic-profile-source"),
            timestamp=NOW,
            logic=LogicKind.HORN_FORWARD,
            max_steps=16,
        ),
        SymbolicActivity(
            id=Id(IdKind.ACTIVITY, "reasoning-symbolic-run"),
            version=Version(7),
            provenance=provenance_ref("reasoning-symbolic-activity"),
            timestamp=NOW,
            method="ceg.symbolic.horn-forward-v1",
        ),
    )

    item = Evidence(
        id=Id(IdKind.EVIDENCE, "reasoning-evidence"),
        version=Version(8),
        provenance=provenance_ref("reasoning-evidence-source"),
        timestamp=NOW,
        observation=Id(IdKind.OBSERVATION, "reasoning-observation"),
        observation_version=Version(2),
        claim=claim,
        link=SourceLink(
            item=Id(IdKind.EVIDENCE, "reasoning-evidence"),
            source=Id(IdKind.SOURCE, "reasoning-source"),
        ),
        direction=EvidenceDirection.SUPPORT,
        label="reasoning evidence",
    )
    dependence = assess_dependence(
        (item,),
        EvidenceActivity(
            id=Id(IdKind.ACTIVITY, "reasoning-dependence-run"),
            version=Version(2),
            provenance=provenance_ref("reasoning-dependence-activity"),
            timestamp=NOW,
            method="ceg.evidence.dependence-v1",
        ),
    )
    probabilistic_result = update_belief(
        BeliefModel(
            id=Id(IdKind.MODEL, "reasoning-belief"),
            version=Version(9),
            provenance=provenance_ref("reasoning-belief-source"),
            timestamp=NOW,
            target=claim,
            target_version=claim_version,
            context=scope,
            model=model,
            prior=Distribution(("true", "false"), (0.5, 0.5)),
        ),
        (EvidenceLikelihood(evidence=item, if_true=0.8, if_false=0.2),),
        dependence,
        ProbabilityActivity(
            id=Id(IdKind.ACTIVITY, "reasoning-probability-run"),
            version=Version(10),
            provenance=provenance_ref("reasoning-probability-activity"),
            timestamp=NOW,
            method="ceg.probabilistic.binary-bayes-v1",
        ),
    )

    argument = Argument(
        id=Id(IdKind.ARGUMENT, "reasoning-argument"),
        version=Version(11),
        provenance=provenance_ref("reasoning-argument-source"),
        timestamp=NOW,
        conclusion=claim,
        conclusion_version=claim_version,
        premises=((item.id, item.version),),
        context=scope,
    )
    argumentation_result = grounded_extension(
        claim,
        claim_version,
        scope,
        (argument,),
        (),
        (),
        SemanticsProfile(
            id=Id(IdKind.MODEL, "reasoning-semantics-profile"),
            version=Version(1),
            provenance=provenance_ref("reasoning-semantics-profile-source"),
            timestamp=NOW,
            semantics=ExtensionSemantics.GROUNDED,
        ),
        ArgumentationActivity(
            id=Id(IdKind.ACTIVITY, "reasoning-argumentation-run"),
            version=Version(12),
            provenance=provenance_ref("reasoning-argumentation-activity"),
            timestamp=NOW,
            method="ceg.argumentation.grounded-v1",
        ),
    )

    request = ReasoningRequest(
        id=Id(IdKind.QUERY, "reasoning-request"),
        version=Version(13),
        provenance=provenance_ref("reasoning-request-source"),
        timestamp=NOW,
        target=claim,
        target_version=claim_version,
        context=scope,
        methods=(
            MethodKind.SYMBOLIC,
            MethodKind.PROBABILISTIC,
            MethodKind.ARGUMENTATION,
        ),
    )
    wrapped = tuple(
        record_method_result(result)
        for result in (symbolic_result, probabilistic_result, argumentation_result)
    )
    composite = compose(
        request,
        wrapped,
        ReasoningActivity(
            id=Id(IdKind.ACTIVITY, "reasoning-compose-run"),
            version=Version(14),
            provenance=provenance_ref("reasoning-compose-activity"),
            timestamp=NOW,
            method="ceg.reasoning.lossless-compose-v1",
        ),
    )

    assert composite.status is CompositeStatus.COMPLETE
    assert composite.target == claim
    assert composite.target_version == claim_version
    assert composite.context is scope
    assert tuple(result.result for result in composite.results) == (
        symbolic_result,
        probabilistic_result,
        argumentation_result,
    )
    assert (symbolic_result.graph, symbolic_result.graph_version) == (
        input_graph.id,
        input_graph.version,
    )
    assert symbolic_result.model_revisions == ((model.id, model.version),)
    assert probabilistic_result.evidence_revisions == ((item.id, item.version),)
    assert argumentation_result.arguments == ((argument.id, argument.version),)

    repository = InMemoryRepositoryAdapter()
    stored = repository.append_record(
        Record(
            id=composite.id,
            version=composite.version,
            provenance=composite.provenance,
            timestamp=composite.timestamp,
            payload=composite,
        )
    )
    assert repository.record(composite.id, composite.version) is stored
    assert stored.payload is composite


def test_retrieval_preserves_graph_entity_revisions_and_audit_envelope():
    claim = Id(IdKind.CLAIM, "retrieval-claim")
    claim_version = Version(4)
    node = Node(
        id=Id(IdKind.NODE, "retrieval-node"),
        version=Version(5),
        provenance=provenance_ref("retrieval-node-source"),
        timestamp=NOW,
        label="contextual lion evidence",
        entity=claim,
        entity_version=claim_version,
    )
    graph = Graph(
        id=Id(IdKind.GRAPH, "retrieval-graph"),
        version=Version(6),
        provenance=provenance_ref("retrieval-graph-source"),
        timestamp=NOW,
        nodes=(node,),
    )
    query = RetrievalQuery(
        id=Id(IdKind.QUERY, "retrieval-query"),
        version=Version(7),
        provenance=provenance_ref("retrieval-query-source"),
        timestamp=NOW,
        terms=("lion",),
        max_candidates=10,
    )
    activity = RetrievalActivity(
        id=Id(IdKind.ACTIVITY, "retrieval-run"),
        version=Version(8),
        provenance=provenance_ref("retrieval-activity"),
        timestamp=NOW,
        method="ceg.retrieval.lexical-recall-v1",
    )

    ranking = retrieve_candidates(graph, query, activity)

    assert (ranking.graph, ranking.graph_version) == (graph.id, graph.version)
    assert (ranking.query, ranking.query_version) == (query.id, query.version)
    assert (ranking.index.graph, ranking.index.graph_version) == (
        graph.id,
        graph.version,
    )
    assert ranking.provenance == activity.provenance
    assert ranking.version == activity.version
    assert len(ranking.candidates) == 1
    candidate = ranking.candidates[0]
    assert (candidate.node, candidate.node_version) == (node.id, node.version)
    assert candidate.provenance == ranking.provenance
    assert (node.entity, node.entity_version) == (claim, claim_version)

    repository = InMemoryRepositoryAdapter()
    stored = repository.append_record(
        Record(
            id=ranking.id,
            version=ranking.version,
            provenance=ranking.provenance,
            timestamp=ranking.timestamp,
            payload=ranking,
        )
    )
    assert repository.record(ranking.id, ranking.version) is stored
    assert stored.payload is ranking


def test_retrieval_context_ontology_to_novelty_preserves_exact_boundaries():
    lineage = InMemoryLineageStore()
    lineage.append_anchor(anchor("root"))
    for value in (
        "novelty-assessment-activity",
        "novelty-context-activity",
    ):
        lineage.append_anchor(anchor(value, "root"))

    prior_claim = Id(IdKind.CLAIM, "novelty-prior-claim")
    prior_version = Version(4)
    node = Node(
        id=Id(IdKind.NODE, "novelty-prior-node"),
        version=Version(5),
        provenance=provenance_ref("novelty-prior-node-source"),
        timestamp=NOW,
        label="lion inhabits Africa",
        entity=prior_claim,
        entity_version=prior_version,
    )
    graph = Graph(
        id=Id(IdKind.GRAPH, "novelty-retrieval-graph"),
        version=Version(6),
        provenance=provenance_ref("novelty-retrieval-graph-source"),
        timestamp=NOW,
        nodes=(node,),
    )
    ranking = retrieve_candidates(
        graph,
        RetrievalQuery(
            id=Id(IdKind.QUERY, "novelty-retrieval-query"),
            version=Version(7),
            provenance=provenance_ref("novelty-retrieval-query-source"),
            timestamp=NOW,
            terms=("lion",),
            max_candidates=10,
        ),
        RetrievalActivity(
            id=Id(IdKind.ACTIVITY, "novelty-retrieval-run"),
            version=Version(8),
            provenance=provenance_ref("novelty-retrieval-activity"),
            timestamp=NOW,
            method="ceg.retrieval.lexical-recall-v1",
        ),
    )
    recalled = ranking.candidates[0]
    assert (recalled.node, recalled.node_version) == (node.id, node.version)
    assert (node.entity, node.entity_version) == (prior_claim, prior_version)

    place = vocabulary_property("novelty-place")
    candidate_scope = Context(
        id=Id(IdKind.CONTEXT, "novelty-candidate-scope"),
        version=Version(9),
        provenance=provenance_ref("novelty-candidate-context-source"),
        timestamp=NOW,
        dimensions=(Dimension(place, "Africa"),),
    )
    prior_scope = Context(
        id=Id(IdKind.CONTEXT, "novelty-prior-scope"),
        version=Version(10),
        provenance=provenance_ref("novelty-prior-context-source"),
        timestamp=NOW,
        dimensions=(Dimension(place, "Africa"),),
    )
    proposed = NoveltyCandidate(
        id=Id(IdKind.CLAIM, "novelty-proposed-claim"),
        version=Version(1),
        provenance=provenance_ref("novelty-proposed-source"),
        timestamp=NOW,
        claim_version=Version(11),
        proposition="lion inhabits Africa",
        context=candidate_scope,
    )
    prior = NoveltyCandidate(
        id=prior_claim,
        version=Version(1),
        provenance=provenance_ref("novelty-prior-source"),
        timestamp=NOW,
        claim_version=prior_version,
        proposition=node.label,
        context=prior_scope,
    )
    activity = NoveltyActivity(
        id=Id(IdKind.ACTIVITY, "novelty-assessment-run"),
        version=Version(12),
        provenance=provenance_ref("novelty-assessment-activity"),
        timestamp=NOW,
        method="ceg.novelty.exact-context-v1",
        context_provenance=provenance_ref("novelty-context-activity"),
    )

    assessment = assess_novelty(proposed, (prior,), activity)

    assert assessment.classification is NoveltyClass.DUPLICATE
    assert (assessment.candidate, assessment.candidate_version) == (
        proposed.id,
        proposed.claim_version,
    )
    assert tuple(zip(assessment.priors, assessment.prior_versions, strict=True)) == (
        (prior_claim, prior_version),
    )
    comparison = assessment.comparisons[0]
    outer_activity = lineage.append_activity(
        Activity(
            id=assessment.activity,
            version=assessment.version,
            provenance=assessment.provenance,
            timestamp=assessment.timestamp,
            label=assessment.method,
        )
    )
    inner_activity = lineage.append_activity(
        Activity(
            id=comparison.context_comparison.activity,
            version=comparison.context_comparison.version,
            provenance=comparison.context_comparison.provenance,
            timestamp=comparison.context_comparison.timestamp,
            label=comparison.context_comparison.method,
        )
    )
    assert (comparison.candidate_context, comparison.candidate_context_version) == (
        candidate_scope.id,
        candidate_scope.version,
    )
    assert (comparison.prior_context, comparison.prior_context_version) == (
        prior_scope.id,
        prior_scope.version,
    )
    assert comparison.context_comparison.provenance == activity.context_provenance
    assert comparison.context_comparison.provenance != assessment.provenance
    assert outer_activity.id != inner_activity.id
    assert lineage.activity(outer_activity.id, outer_activity.version) is outer_activity
    assert lineage.activity(inner_activity.id, inner_activity.version) is inner_activity
    assert lineage.latest_anchor(assessment.provenance.record) is not None
    assert (
        lineage.latest_anchor(comparison.context_comparison.provenance.record)
        is not None
    )

    repository = InMemoryRepositoryAdapter()
    stored = repository.append_record(
        Record(
            id=assessment.id,
            version=assessment.version,
            provenance=assessment.provenance,
            timestamp=assessment.timestamp,
            payload=assessment,
        )
    )
    assert repository.record(assessment.id, assessment.version) is stored
    assert stored.payload is assessment
