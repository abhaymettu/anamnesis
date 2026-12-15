"""Pure, disposable views over attributed events. No I/O, persistence or authority.

The caller binds roles, source references, fields and subjects. Values are source
excerpts, not model-authored summaries. Ordering is (time, sequence). Conflicting
identities are errors, not instructions to guess which source was genuine.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Tuple


@dataclass(frozen=True)
class Change:
    item: str
    field: str
    ref: str
    time: int
    sequence: int
    actor: str
    kind: str
    text: str
    target: str = ""
    span: int = 0


@dataclass(frozen=True)
class Term:
    field: str
    kind: str
    text: str
    sources: Tuple[str, ...]

    @property
    def version(self):
        data = self.field, self.kind, self.text, self.sources
        return sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


@dataclass(frozen=True)
class View:
    item: str
    terms: Tuple[Term, ...]
    suggestions: Tuple[Term, ...]
    reports: Tuple[Term, ...]
    retired: Tuple[Term, ...]
    unresolved: Tuple[str, ...]

    def dependencies(self, fields=None):
        """A whole view depends on field membership too. A fragment names its fields."""
        active = self.terms + self.suggestions + self.reports
        versions = {(t.field, t.kind, t.version) for t in active
                    if fields is None or t.field in fields}
        if self.unresolved:
            versions.add(("", "review", sha256(json.dumps(self.unresolved).encode()).hexdigest()))
        return tuple(sorted(versions))

    def derive(self, fields=None):
        subset = None if fields is None else tuple(sorted(set(fields)))
        return Dependency(self.item, subset, self.dependencies(subset))


@dataclass(frozen=True)
class Dependency:
    item: str
    fields: object
    versions: tuple

    def current(self, view):
        """Can this particular derived output be reused after a change?"""
        return self.item == view.item and self.versions == view.dependencies(self.fields)


def project(item, events, *, before=None):
    """Resolve one work item as of an exclusive time, without rewriting sources.

    A confirmation targets exactly one earlier offer. It cannot lift a hold,
    apply an older offer after a field changed, or transform a report into a
    decision. A restriction needs an explicit owner release on the same field.
    Any permission statement remains a historical statement, never a grant
    of capabilities by this function.
    """
    if not isinstance(item, str) or not item:
        raise ValueError("missing work item")
    selected = [e for e in events if e.item == item and (before is None or e.time < before)]
    active, plans, reports, retired, unknown = {}, {}, {}, [], []
    seen, identities, positions = {}, {}, {}
    for ev in sorted(selected, key=lambda e: (e.time, e.sequence, e.span)):
        if (not all(isinstance(v, str) and v.strip() for v in (ev.ref, ev.field, ev.text))
                or type(ev.time) is not int or type(ev.sequence) is not int or type(ev.span) is not int or ev.span < 0):
            raise ValueError("invalid source")
        identity = ev.actor, ev.time, ev.sequence
        if (identities.setdefault(ev.ref, identity) != identity
                or positions.setdefault((ev.time, ev.sequence), ev.ref) != ev.ref):
            raise ValueError("ambiguous source identity or chronology")
        key = ev.ref, ev.field, ev.span
        if key in seen:
            if seen[key] != ev:
                raise ValueError("conflicting excerpt for one source and field")
            continue
        seen[key] = ev
        f = ev.field
        if ev.kind == "quote":
            continue
        if ev.kind == "report" and ev.actor in {"assistant", "worker", "tool"}:
            # A late worker report may refer to an obsolete instruction.
            if ev.target and (f not in active or ev.target != active[f].sources[-1]):
                retired.append(Term(f, "report", ev.text, (ev.ref,)))
                continue
            if f in reports:
                retired.append(reports[f])
            reports[f] = Term(f, "report", ev.text, (ev.ref,))
            continue
        if ev.kind == "propose" and ev.actor in {"assistant", "worker", "owner"}:
            if f in plans:
                retired.append(plans.pop(f))
            plans[f] = Term(f, "proposal", ev.text, (ev.ref,))
            continue
        if ev.actor != "owner":
            unknown.append(ev.ref)
            continue
        existing = active.get(f)
        if ev.kind == "expire":
            # A withdrawal can cover several previous permission statements.
            # It never consumes a requirement or a hold.
            if existing and existing.kind == "permission" and existing.sources == (ev.target,):
                retired.append(active.pop(f))
                if f in reports:
                    retired.append(reports.pop(f))
            else:
                unknown.append(ev.ref)
            continue
        if ev.kind in ("clarify", "decline"):
            offer = plans.get(f)
            if not offer or offer.sources != (ev.target,) or ev.target == ev.ref:
                unknown.append(ev.ref)
                continue
            kind = "unresolved" if ev.kind == "clarify" else "declined"
            plans[f] = Term(f, kind, offer.text, (ev.target, ev.ref))
            continue
        if ev.kind == "confirm":
            offer = plans.get(f)
            if (not offer or offer.sources != (ev.target,) or ev.target == ev.ref
                    or (existing and existing.kind in ("hold", "permission", "withdraw"))):
                unknown.append(ev.ref)
                continue
            value = Term(f, "accepted", offer.text, (ev.target, ev.ref))
        elif ev.kind in ("set", "hold", "withdraw", "permission", "release"):
            if existing and existing.kind == "hold" and ev.kind not in ("hold", "release"):
                unknown.append(ev.ref)
                continue
            if ev.kind == "release" and (not existing or existing.kind != "hold"
                                         or existing.sources != (ev.target,)):
                unknown.append(ev.ref)
                continue
            links = (ev.target, ev.ref) if ev.kind == "release" else (ev.ref,)
            value = Term(f, ev.kind, ev.text, links)
        else:
            unknown.append(ev.ref)
            continue
        if existing:
            retired.append(existing)
        if f in plans:
            prior = plans.pop(f)
            if ev.kind != "confirm":
                retired.append(prior)
        if f in reports:
            retired.append(reports.pop(f))
        active[f] = value
    return View(item, tuple(active.values()), tuple(plans.values()), tuple(reports.values()),
                tuple(retired), tuple(dict.fromkeys(unknown)))
