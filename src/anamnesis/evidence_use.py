"""Scope an already checked observation to the present question.

Times are producer-supplied event positions on one strict order. Sample groups
identify overlapping units, never individual people. This is evidence triage,
not verification of a study's external validity or a statistical test.
"""

from collections.abc import Mapping
from dataclasses import dataclass

if __package__:
    from .support_graph import Finding
else:
    from support_graph import Finding


@dataclass(frozen=True)
class Design:
    mode: str
    locked: int | None
    opened: int | None
    groups: frozenset[str]
    conditions: Mapping[str, str]


@dataclass(frozen=True)
class Retry:
    when: Mapping[str, str]
    reason: str


def compare(needed, given):
    """Keep unknowns separate from a known change. Extra facts are irrelevant."""
    missing = sorted(k for k in needed if k not in given)
    changed = sorted(k for k in needed if k in given and given[k] != needed[k])
    return tuple(missing), tuple(changed)


def assess(
    balance: str,
    design: Design,
    given: Mapping[str, str],
    exposed: frozenset[str] | None,
    retry: Retry | None = None,
) -> Finding:
    """Given verified records from before the query, identify one next action.

    'exposed' is the union of covered groups seen on or before first opening
    for this attempt. None means coverage is unknown. An explicit reason to
    retry needs all named premises to have changed to the specified values,
    with the rest still true. A reassessment is never a positive finding.
    """
    if balance in ("disputed", "review", "qualified"):
        return Finding("review", (balance,))
    if balance not in ("held", "failed"):
        return Finding("repair", (balance,))
    if (
        design.mode not in ("precommitted", "selected")
        or design.locked is None
        or design.opened is None
        or not design.groups
        or not design.conditions
        or exposed is None
    ):
        return Finding("repair", ("scope, chronology or sample coverage unknown",))
    risks = []
    if design.mode == "selected":
        risks.append("chosen after inspection")
    if design.locked >= design.opened:
        risks.append("no prior commitment")
    if design.groups & exposed:
        risks.append("sample previously exposed")
    missing, changed = compare(design.conditions, given)
    if missing:
        return Finding("repair", tuple("unknown " + k for k in missing) + tuple(risks))
    if risks:
        return Finding("explore", tuple(risks) + tuple("changed " + k for k in changed))
    if changed:
        if (
            balance == "failed"
            and retry
            and retry.reason.strip()
            and set(changed) == set(retry.when)
            and all(given[k] == target for k, target in retry.when.items())
        ):
            return Finding(
                "retry", (retry.reason,) + tuple("changed " + k for k in changed)
            )
        return Finding("repair", tuple("changed " + k for k in changed))
    if balance == "failed":
        return Finding("skip", ("same failure conditions",))
    return Finding("use", (), design.groups)
