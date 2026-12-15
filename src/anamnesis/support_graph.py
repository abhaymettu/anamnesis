"""Evaluate only the evidence needed for one result. No store, I/O or model.

'All' joins requirements. 'Any' picks between sufficient routes. 'Agree'
combines judgments of the *same* proposition. 'Replicate' additionally checks
for shared sample groups. It does not establish statistical independence.

Leaf readers must validate source identity, dates, scope and version. Return
an unavailable finding if a leaf has no binding. Never turn a missing challenge
into positive evidence. Current results are advisory and carry no authority.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    action: str
    reasons: tuple[str, ...] = ()
    groups: frozenset[str] = frozenset()

    def __post_init__(self):
        if self.action not in {
            "use",
            "skip",
            "retry",
            "explore",
            "review",
            "repair",
            "unavailable",
        }:
            raise ValueError("unknown evidence action")
        if not isinstance(self.groups, frozenset) or not all(
            isinstance(g, str) and g.strip() for g in self.groups
        ):
            raise ValueError("expected immutable group identifiers")


def _combine(operator, inputs):
    actions = {x.action for x in inputs}
    used = [x for x in inputs if x.action == "use"]
    if operator == "any" and used:
        # A different working method is sufficient. Keep every branch and
        # its explanation in the returned graph so no lost proof is hidden.
        return Finding("use", (), frozenset().union(*(x.groups for x in used)))
    if "review" in actions:
        return Finding("review", ("unresolved challenge",))
    if operator in ("agree", "replicate") and {"use", "skip"} <= actions:
        return Finding("review", ("contradictory findings",))
    if len(used) == len(inputs):
        groups = frozenset().union(*(x.groups for x in inputs))
        if operator == "replicate":
            if any(not x.groups for x in inputs):
                return Finding("repair", ("sample identity missing",))
            if len(groups) != sum(len(x.groups) for x in inputs):
                return Finding("repair", ("shared samples or source",))
        return Finding("use", (), groups)
    if len(actions) == 1:
        return Finding(inputs[0].action, ("see component evidence",))
    # A negative result for one component is not a negative result for the
    # whole project. Give the caller the exact open edges to repair instead.
    return Finding("repair", ("incomplete support",))


def resolve(goal, steps, read):
    """Resolve a DAG in demand order. Each reachable key is read once.

    A step is (operator, *keys). Terminals are resolved by read(key). The
    result maps every visited key to its finding, children before parents.
    A surrounding transaction or immutable snapshot owns consistency.
    """
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("missing goal")
    out, active = {}, set()
    work = [(goal, False)]
    while work:
        key, finish = work.pop()
        if key in out:
            continue
        if key not in steps:
            value = read(key)
            if not isinstance(value, Finding):
                raise ValueError("unbound leaf " + key)
            out[key] = value
            continue
        step = steps[key]
        if (
            not isinstance(step, (list, tuple))
            or len(step) < 2
            or not all(isinstance(x, str) and x.strip() for x in step)
            or step[0] not in ("any", "all", "agree", "replicate")
            or (step[0] == "replicate" and len(step) < 3)
            or len(set(step[1:])) != len(step) - 1
        ):
            raise ValueError("invalid step " + key)
        if finish:
            active.remove(key)
            out[key] = _combine(step[0], [out[x] for x in step[1:]])
        else:
            if key in active:
                raise ValueError("circular support at " + key)
            active.add(key)
            work.append((key, True))
            work.extend((x, False) for x in reversed(step[1:]))
    return out
