"""Grounded Dung extension baseline with explicit annotative support."""

from __future__ import annotations

import hashlib

from context import Context
from core import (
    Acceptability,
    AmbiguityError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from .domain import (
    MAX_ARGUMENTS,
    MAX_RELATIONS,
    Argument,
    ArgumentationActivity,
    ArgumentEvaluation,
    Attack,
    Extension,
    ExtensionSemantics,
    SemanticsProfile,
    Support,
)


def grounded_extension(
    target: Id,
    target_version: Version,
    context: Context,
    arguments: tuple[Argument, ...],
    attacks: tuple[Attack, ...],
    supports: tuple[Support, ...],
    profile: SemanticsProfile,
    activity: ArgumentationActivity,
) -> Extension:
    """Compute the least fixed point of Dung's characteristic function.

    Support relations are retained but annotative; they do not alter standard
    grounded acceptability [DUNG-1995].
    """

    if not isinstance(target, Id) or target.kind is not IdKind.CLAIM:
        raise MalformedInputError("target must be a CLAIM-kind Id")
    if not isinstance(target_version, Version):
        raise MalformedInputError("target_version must be a Version")
    if not isinstance(context, Context):
        raise MalformedInputError("context must be a Context")
    if not isinstance(arguments, tuple) or not all(
        isinstance(item, Argument) for item in arguments
    ):
        raise MalformedInputError("arguments must be a tuple of Argument")
    if not isinstance(attacks, tuple) or not all(
        isinstance(item, Attack) for item in attacks
    ):
        raise MalformedInputError("attacks must be a tuple of Attack")
    if not isinstance(supports, tuple) or not all(
        isinstance(item, Support) for item in supports
    ):
        raise MalformedInputError("supports must be a tuple of Support")
    if len(arguments) > MAX_ARGUMENTS:
        raise ResourceLimitError(f"framework exceeds {MAX_ARGUMENTS} arguments")
    if len(attacks) + len(supports) > MAX_RELATIONS:
        raise ResourceLimitError(f"framework exceeds {MAX_RELATIONS} relations")
    if (
        not isinstance(profile, SemanticsProfile)
        or profile.semantics is not ExtensionSemantics.GROUNDED
    ):
        raise MalformedInputError("profile must select grounded semantics")
    if not isinstance(activity, ArgumentationActivity):
        raise MalformedInputError("activity must be an ArgumentationActivity")

    revisions = tuple((item.id, item.version) for item in arguments)
    if len(set(revisions)) != len(revisions) or len(
        {item.id for item in arguments}
    ) != len(arguments):
        raise MalformedInputError(
            "arguments must have distinct stable IDs and revisions"
        )
    known = set(revisions)
    for attack in attacks:
        if attack.attacker not in known:
            raise MalformedInputError("relation source revision is absent")
        if attack.target not in known:
            raise MalformedInputError("relation target revision is absent")
    for support in supports:
        if support.supporter not in known:
            raise MalformedInputError("relation source revision is absent")
        if support.target not in known:
            raise MalformedInputError("relation target revision is absent")
    if len({item.id for item in (*attacks, *supports)}) != len(attacks) + len(supports):
        raise MalformedInputError("attack/support relation IDs must be unique")
    if any(
        activity.provenance == item.provenance
        for item in (*arguments, *attacks, *supports)
    ) or activity.provenance in (profile.provenance, context.provenance):
        raise MalformedInputError(
            "activity provenance must be distinct from framework/profile inputs"
        )

    if any(item.context != context for item in arguments):
        raise AmbiguityError(
            "arguments from different context revisions require separate evaluation"
        )

    attackers: dict[tuple[Id, Version], set[tuple[Id, Version]]] = {
        revision: set() for revision in revisions
    }
    attacked_by: dict[tuple[Id, Version], set[tuple[Id, Version]]] = {
        revision: set() for revision in revisions
    }
    for attack in attacks:
        attackers[attack.target].add(attack.attacker)
        attacked_by[attack.attacker].add(attack.target)

    accepted: set[tuple[Id, Version]] = set()
    while True:
        defended = {
            argument
            for argument in revisions
            if all(
                any(attacker in attacked_by[defender] for defender in accepted)
                for attacker in attackers[argument]
            )
        }
        if defended == accepted:
            break
        accepted = defended
    rejected = {attacked for defender in accepted for attacked in attacked_by[defender]}
    undecided = set(revisions) - accepted - rejected
    order = {revision: position for position, revision in enumerate(revisions)}
    ordered = lambda values: tuple(sorted(values, key=order.__getitem__))
    accepted_values = ordered(accepted)
    rejected_values = ordered(rejected)
    undecided_values = ordered(undecided)
    states = {
        **{item: Acceptability.ACCEPTABLE for item in accepted},
        **{item: Acceptability.REJECTED for item in rejected},
        **{item: Acceptability.UNDECIDED for item in undecided},
    }
    evaluations = tuple(
        ArgumentEvaluation(
            argument=identifier,
            version=version,
            acceptability=states[(identifier, version)],
        )
        for identifier, version in revisions
    )
    digest = hashlib.sha256(
        repr(
            (
                activity.id,
                activity.version,
                target,
                target_version,
                revisions,
                attacks,
                supports,
                profile.id,
                profile.version,
            )
        ).encode()
    ).hexdigest()
    uncertainty = None
    if not arguments:
        uncertainty = "the argumentation framework is empty"
    elif not any(
        item.conclusion == target and item.conclusion_version == target_version
        for item in arguments
    ):
        uncertainty = "no argument in the framework concludes the target revision"
    return Extension(
        id=Id(IdKind.RESULT, f"grounded-extension:{digest}"),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        target=target,
        target_version=target_version,
        context=context,
        arguments=revisions,
        attacks=tuple((item.id, item.version) for item in attacks),
        supports=tuple((item.id, item.version) for item in supports),
        evaluations=evaluations,
        accepted=accepted_values,
        rejected=rejected_values,
        undecided=undecided_values,
        profile=(profile.id, profile.version),
        activity=activity.id,
        method=activity.method,
        uncertainty=uncertainty,
    )
