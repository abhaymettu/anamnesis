"""Challenge one interpretation while preserving its source and earlier readings."""

from dataclasses import dataclass, replace
from hashlib import sha256
from heapq import heappop, heappush
from types import MappingProxyType
from typing import Mapping

from .support_graph import Finding, _combine, resolve


def _checked(value):
    if (not isinstance(value, Finding) or not isinstance(value.reasons, tuple)
            or not all(isinstance(reason, str) for reason in value.reasons)):
        raise ValueError("expected a finding with immutable reasons")
    return value


@dataclass(frozen=True)
class Reading:
    ref: str
    digest: str
    finding: Finding

    def __post_init__(self):
        if (not isinstance(self.ref, str) or not self.ref.strip()
                or not isinstance(self.digest, str) or len(self.digest) != 64
                or any(c not in "0123456789abcdef" for c in self.digest)):
            raise ValueError("expected a reference and a SHA-256 digest")
        _checked(self.finding)

    @classmethod
    def capture(cls, ref, raw, finding):
        """Bind an initial interpretation to exact bytes. Only the caller keeps the bytes."""
        if not isinstance(raw, bytes):
            raise ValueError("expected source bytes")
        return cls(ref, sha256(raw).hexdigest(), finding)


@dataclass(frozen=True)
class Challenge:
    event: str
    cause: str
    key: str
    original: Reading
    previous_event: str | None
    before: Finding


@dataclass(frozen=True)
class Revision:
    challenge: Challenge
    status: str
    after: Finding
    rechecked: tuple[str, ...]
    changed: tuple[str, ...]


def _reread(check, reopen, verify):
    raw = reopen(check.original.ref)
    if raw is None:
        return "missing", Finding("unavailable", ("source missing",))
    if not isinstance(raw, bytes):
        raise ValueError("expected bytes or None")
    if sha256(raw).hexdigest() != check.original.digest:
        return "changed", Finding("repair", ("source version changed",))
    value = verify(check.key, raw)
    if value is None:
        return "unresolved", Finding("review", ("interpretation unresolved",))
    value = _checked(value)
    if value.action in {"review", "unavailable"}:
        return "unresolved", value
    return ("confirmed" if value == check.before else "corrected"), value


@dataclass(frozen=True)
class Snapshot:
    readings: Mapping[str, Reading]
    findings: Mapping[str, Finding]
    history: tuple[Revision, ...]
    _steps: Mapping[str, tuple]
    _parents: Mapping[str, tuple]
    _rank: Mapping[str, int]

    def challenge(self, key, cause, event):
        """Name a unique incident against this leaf's current reading."""
        if key not in self.readings or cause not in {"contradiction", "correction", "failed_reuse"}:
            raise ValueError("expected a tracked leaf and a supported cause")
        if not isinstance(event, str) or not event.strip():
            raise ValueError("missing event identity")
        last = None
        for revision in reversed(self.history):
            prior = revision.challenge
            if prior.event == event:
                if (prior.key, prior.cause) != (key, cause):
                    raise ValueError("conflicting event identity")
                return prior
            if last is None and prior.key == key:
                last = prior.event
        return Challenge(event, cause, key, self.readings[key], last, self.findings[key])

    def repair(self, check, reopen, verify):
        """Reopen one source, run the caller's check and return an immutable snapshot."""
        if self.challenge(check.key, check.cause, check.event) != check:
            raise ValueError("stale or conflicting challenge")
        if any(r.challenge.event == check.event for r in self.history):
            return self

        status, value = _reread(check, reopen, verify)
        findings = dict(self.findings)
        pending, queued, rechecked, changed = [], set(), [], []

        def update(key, result):
            rechecked.append(key)
            if findings[key] == result:
                return
            findings[key] = result
            changed.append(key)
            for parent in self._parents.get(key, ()):
                if parent not in queued:
                    queued.add(parent)
                    heappush(pending, (self._rank[parent], parent))

        update(check.key, value)
        while pending:
            _, key = heappop(pending)
            rule, *children = self._steps[key]
            update(key, _combine(rule, [findings[k] for k in children]))
        record = Revision(check, status, value, tuple(rechecked), tuple(changed))
        return replace(self, findings=MappingProxyType(findings), history=self.history + (record,))


def track(goal, steps, read):
    """Like resolve(), with a Reading per leaf and an index of the reached edges."""
    readings, rules, parents = {}, {}, {}

    def leaf(key):
        source = read(key)
        if not isinstance(source, Reading):
            raise ValueError("expected a bound reading")
        readings[key] = source
        return source.finding

    findings = resolve(goal, steps, leaf)
    for key in findings:
        if key not in readings:
            rules[key] = tuple(steps[key])
            for child in rules[key][1:]:
                parents.setdefault(child, []).append(key)
    rank = {key: i for i, key in enumerate(findings)}
    return Snapshot(MappingProxyType(readings), MappingProxyType(findings), (),
                    MappingProxyType(rules), MappingProxyType({k: tuple(v) for k, v in parents.items()}),
                    MappingProxyType(rank))
