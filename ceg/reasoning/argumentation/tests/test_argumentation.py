from dataclasses import replace

import pytest
from core import Acceptability, AmbiguityError, Id, IdKind, MalformedInputError, Version

from argumentation import Attack, Support, grounded_extension
from conftest import (
    NOW,
    argument,
    argument_activity,
    claim,
    context,
    provenance,
    semantics_profile,
)


def relation(cls, value, source, target):
    field = "attacker" if cls is Attack else "supporter"
    return cls(
        id=Id(IdKind.EDGE, value),
        version=Version(1),
        provenance=provenance(f"{value}-source"),
        timestamp=NOW,
        **{field: (source.id, source.version)},
        target=(target.id, target.version),
    )


def evaluate(arguments, attacks=(), supports=(), scope=None):
    return grounded_extension(
        claim(),
        Version(4),
        scope or context(),
        arguments,
        attacks,
        supports,
        semantics_profile(),
        argument_activity(),
    )


def test_unattacked_argument_is_accepted():
    item = argument("a")
    result = evaluate((item,))
    assert result.accepted == ((item.id, item.version),)
    assert result.evaluations[0].acceptability is Acceptability.ACCEPTABLE
    assert result.context == item.context


def test_attack_rejects_target_and_preserves_exact_relation_revision():
    attacker, target = argument("a"), argument("b")
    attack = relation(Attack, "a-attacks-b", attacker, target)
    result = evaluate((attacker, target), (attack,))
    assert result.accepted == ((attacker.id, attacker.version),)
    assert result.rejected == ((target.id, target.version),)
    assert result.attacks == ((attack.id, attack.version),)


def test_mutual_attack_and_self_attack_are_undecided():
    left, right = argument("left"), argument("right")
    mutual = (
        relation(Attack, "left-right", left, right),
        relation(Attack, "right-left", right, left),
    )
    assert set(evaluate((left, right), mutual).undecided) == {
        (left.id, left.version),
        (right.id, right.version),
    }
    self_attacking = argument("self")
    result = evaluate(
        (self_attacking,),
        (relation(Attack, "self-attack", self_attacking, self_attacking),),
    )
    assert result.undecided == ((self_attacking.id, self_attacking.version),)


def test_defended_argument_enters_grounded_extension():
    a, b, c = argument("a"), argument("b"), argument("c")
    attacks = (
        relation(Attack, "a-b", a, b),
        relation(Attack, "b-c", b, c),
    )
    result = evaluate((a, b, c), attacks)
    assert result.accepted == ((a.id, a.version), (c.id, c.version))
    assert result.rejected == ((b.id, b.version),)


def test_support_is_retained_but_does_not_change_dung_acceptability():
    left, right = argument("left"), argument("right")
    support = relation(Support, "left-supports-right", left, right)
    result = evaluate((left, right), supports=(support,))
    assert result.accepted == ((left.id, left.version), (right.id, right.version))
    assert result.supports == ((support.id, support.version),)


def test_empty_framework_abstains_and_preserves_context():
    scope = context("empty-scope")
    result = evaluate((), scope=scope)
    assert result.arguments == ()
    assert result.context == scope
    assert result.uncertainty


def test_mixed_contexts_are_ambiguous_not_silently_merged():
    with pytest.raises(AmbiguityError):
        evaluate((argument("a"), argument("b", scope=context("other"))))


def test_dangling_attack_revision_is_rejected():
    left, right = argument("left"), argument("right")
    attack = relation(Attack, "left-right", left, right)
    with pytest.raises(MalformedInputError):
        evaluate((left,), (attack,))


def test_activity_provenance_must_be_separate():
    item = argument("a")
    activity = argument_activity()
    bad = type(activity)(
        id=activity.id,
        version=activity.version,
        provenance=item.provenance,
        timestamp=activity.timestamp,
        method=activity.method,
    )
    with pytest.raises(MalformedInputError):
        grounded_extension(
            claim(), Version(4), context(), (item,), (), (), semantics_profile(), bad
        )


def test_public_extension_rejects_evaluation_partition_disagreement():
    item = argument("a")
    result = evaluate((item,))
    bad_evaluation = replace(
        result.evaluations[0], acceptability=Acceptability.REJECTED
    )
    with pytest.raises(MalformedInputError):
        replace(result, evaluations=(bad_evaluation,))
