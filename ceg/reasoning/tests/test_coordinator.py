import pytest
from core import AdversarialInputError, Id, IdKind, MalformedInputError, Version

from argumentation import grounded_extension
from conftest import (
    NOW,
    argument,
    argument_activity,
    belief,
    claim,
    context,
    dependence,
    evidence,
    likelihood,
    logic_profile,
    probability_activity,
    provenance,
    semantics_profile,
    symbolic_activity,
    theory,
)
from probabilistic import update_belief
from reasoning import (
    CompositeStatus,
    MethodKind,
    ReasoningActivity,
    ReasoningRequest,
    compose,
    record_method_result,
)
from symbolic import Literal, infer


def request(
    methods=(MethodKind.SYMBOLIC, MethodKind.PROBABILISTIC, MethodKind.ARGUMENTATION),
):
    return ReasoningRequest(
        id=Id(IdKind.QUERY, "reasoning-request"),
        version=Version(1),
        provenance=provenance("request-source"),
        timestamp=NOW,
        target=claim(),
        target_version=Version(4),
        context=context(),
        methods=methods,
    )


def activity():
    return ReasoningActivity(
        id=Id(IdKind.ACTIVITY, "compose-run"),
        version=Version(7),
        provenance=provenance("compose-run"),
        timestamp=NOW,
        method="ceg.reasoning.lossless-compose-v1",
    )


def results():
    scope = context()
    symbolic = infer(
        theory(facts=(Literal("target"),), scope=scope),
        logic_profile(),
        symbolic_activity(),
    )
    item = evidence("coordinator")
    probabilistic = update_belief(
        belief(scope),
        (likelihood(item),),
        dependence((item,)),
        probability_activity(),
    )
    argumentation = grounded_extension(
        claim(),
        Version(4),
        scope,
        (argument("coordinator", scope=scope),),
        (),
        (),
        semantics_profile(),
        argument_activity(),
    )
    return tuple(
        record_method_result(item) for item in (symbolic, probabilistic, argumentation)
    )


def test_complete_composition_preserves_each_method_result_without_scalarizing():
    method_results = results()
    composite = compose(request(), method_results, activity())
    assert composite.status is CompositeStatus.COMPLETE
    assert composite.missing == ()
    assert composite.results == method_results
    assert tuple(item.result for item in composite.results) == tuple(
        item.result for item in method_results
    )
    assert composite.context == request().context


def test_partial_composition_is_explicit_abstention():
    composite = compose(request(), results()[:1], activity())
    assert composite.status is CompositeStatus.PARTIAL
    assert composite.missing == (
        MethodKind.PROBABILISTIC,
        MethodKind.ARGUMENTATION,
    )
    assert composite.uncertainty


def test_results_are_canonicalized_to_request_order():
    method_results = results()
    composite = compose(request(), tuple(reversed(method_results)), activity())
    assert tuple(item.method for item in composite.results) == request().methods


def test_duplicate_method_result_is_adversarial():
    symbolic = results()[0]
    with pytest.raises(AdversarialInputError):
        compose(request(), (symbolic, symbolic), activity())


def test_unrequested_method_is_rejected():
    with pytest.raises(MalformedInputError):
        compose(request((MethodKind.SYMBOLIC,)), (results()[1],), activity())


def test_context_mismatch_is_rejected():
    symbolic = results()[0]
    different = request((MethodKind.SYMBOLIC,))
    different = type(different)(
        id=different.id,
        version=different.version,
        provenance=different.provenance,
        timestamp=different.timestamp,
        target=different.target,
        target_version=different.target_version,
        context=context("different"),
        methods=different.methods,
    )
    with pytest.raises(MalformedInputError):
        compose(different, (symbolic,), activity())


def test_method_wrapper_preserves_payload_envelope_and_kind():
    wrapped = results()[0]
    assert wrapped.method is MethodKind.SYMBOLIC
    assert wrapped.version == wrapped.result.version
    assert wrapped.provenance == wrapped.result.provenance
    assert wrapped.timestamp == wrapped.result.timestamp


def test_composition_activity_provenance_must_be_distinct():
    value = request((MethodKind.SYMBOLIC,))
    bad = ReasoningActivity(
        id=Id(IdKind.ACTIVITY, "bad-compose"),
        version=Version(1),
        provenance=value.provenance,
        timestamp=NOW,
        method="bad",
    )
    with pytest.raises(MalformedInputError):
        compose(value, (results()[0],), bad)
