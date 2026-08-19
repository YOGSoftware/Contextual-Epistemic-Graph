from dataclasses import replace

import pytest
from core import MalformedInputError, ResourceLimitError

from conftest import logic_profile, symbolic_activity, theory
from symbolic import EntailmentStatus, Literal, Rule, infer


def test_forward_entailment_has_ordered_proof_and_preserves_inputs():
    a, b, c = Literal("a"), Literal("b"), Literal("c")
    value = theory(
        facts=(a,),
        rules=(Rule("a-to-b", (a,), b), Rule("b-to-c", (b,), c)),
        target=c,
    )
    result = infer(value, logic_profile(), symbolic_activity())
    assert result.status is EntailmentStatus.ENTAILED
    assert tuple(step.rule for step in result.positive_trace.steps) == (
        "a-to-b",
        "b-to-c",
    )
    assert result.context == value.context
    assert result.graph_version == value.graph.version
    assert result.model_revisions == ((value.models[0].id, value.models[0].version),)
    assert result.provenance == symbolic_activity().provenance


@pytest.mark.parametrize(
    ("facts", "status"),
    [
        ((Literal("target", True),), EntailmentStatus.CONTRADICTED),
        ((Literal("target"), Literal("target", True)), EntailmentStatus.BOTH),
        ((Literal("other"),), EntailmentStatus.UNKNOWN),
    ],
)
def test_contradiction_both_and_open_world_unknown(facts, status):
    result = infer(theory(facts=facts), logic_profile(), symbolic_activity())
    assert result.status is status
    assert (result.uncertainty is not None) is (status is EntailmentStatus.UNKNOWN)


def test_target_fact_has_valid_zero_step_trace():
    result = infer(
        theory(facts=(Literal("target"),)), logic_profile(), symbolic_activity()
    )
    assert result.positive_trace.steps == ()


def test_step_limit_is_a_typed_resource_failure():
    a, b, c = Literal("a"), Literal("b"), Literal("c")
    value = theory(
        facts=(a,),
        rules=(Rule("one", (a,), b), Rule("two", (b,), c)),
        target=c,
    )
    with pytest.raises(ResourceLimitError):
        infer(value, logic_profile(max_steps=1), symbolic_activity())


def test_activity_provenance_must_be_separate():
    activity = symbolic_activity()
    value = theory(facts=(Literal("target"),))
    activity = type(activity)(
        id=activity.id,
        version=activity.version,
        provenance=value.provenance,
        timestamp=activity.timestamp,
        method=activity.method,
    )
    with pytest.raises(MalformedInputError):
        infer(value, logic_profile(), activity)


def test_rule_and_literal_reject_malformed_untrusted_values():
    with pytest.raises(MalformedInputError):
        Literal("bad\nvalue")
    with pytest.raises(MalformedInputError):
        Rule("empty", (), Literal("x"))
    with pytest.raises(MalformedInputError):
        Rule("duplicate", (Literal("x"), Literal("x")), Literal("y"))


def test_inference_is_deterministic():
    value = theory(
        facts=(Literal("a"),),
        rules=(Rule("derive", (Literal("a"),), Literal("target")),),
    )
    assert infer(value, logic_profile(), symbolic_activity()) == infer(
        value, logic_profile(), symbolic_activity()
    )


def test_public_result_rejects_a_trace_for_another_literal():
    result = infer(
        theory(facts=(Literal("target"),)), logic_profile(), symbolic_activity()
    )
    wrong = replace(result.positive_trace, conclusion=Literal("other"))
    with pytest.raises(MalformedInputError):
        replace(result, positive_trace=wrong)
