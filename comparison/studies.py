"""Fictional records and independent expected actions for the same target."""
from dataclasses import dataclass, replace

from anamnesis import Design, Retry


@dataclass(frozen=True)
class Record:
    balance: str
    design: Design
    given: dict
    exposed: frozenset | None = frozenset()
    retry: Retry | None = None


INITIAL = {"target": "startup", "reader": "v1"}
BASE = Record("held", Design("precommitted", 1, 3, frozenset(["red"]), INITIAL), INITIAL)
OTHER = replace(BASE, design=replace(BASE.design, groups=frozenset(["blue"])))
MISS = replace(BASE, balance="failed", retry=Retry({"reader": "v2"}, "v2 reads the date column"))
SHIFT = replace(BASE, given=dict(INITIAL, target="throughput"))
STALE = replace(BASE, balance="stale")
CHALLENGE = replace(BASE, balance="disputed")
# Case, ordered inputs, dependency rule, reference action.
CASES = [
    ("original", [BASE], "", "use"),
    ("irrelevant edit", [replace(BASE, given=dict(INITIAL, layout="wide"))], "", "use"),
    ("target changed", [SHIFT], "", "repair"),
    ("target missing", [replace(BASE, given={"reader": "v1"})], "", "repair"),
    ("known exposure", [replace(BASE, exposed=frozenset(["red"]))], "", "explore"),
    ("different sample", [replace(BASE, exposed=frozenset(["green"]))], "", "use"),
    ("history unknown", [replace(BASE, exposed=None)], "", "repair"),
    ("selected", [replace(BASE, design=replace(BASE.design, mode="selected"))], "", "explore"),
    ("lock too late", [replace(BASE, design=replace(BASE.design, locked=3))], "", "explore"),
    ("unsupported", [STALE], "", "repair"),
    ("already failed", [MISS], "", "skip"),
    ("known fix", [replace(MISS, given=dict(INITIAL, reader="v2"))], "", "retry"),
    ("wrong fix", [replace(MISS, given=dict(INITIAL, reader="v3"))], "", "repair"),
    ("extra change", [replace(MISS, given=dict(SHIFT.given, reader="v2"))], "", "repair"),
    ("no diagnosis", [replace(MISS, retry=None, given=dict(INITIAL, reader="v2"))], "", "repair"),
    ("challenge", [CHALLENGE], "", "review"),
    ("same question", [BASE, MISS], "agree", "review"),
    ("separate routes", [BASE, MISS], "any", "use"),
    ("one stale option", [STALE, OTHER], "any", "use"),
    ("one stale requirement", [STALE, OTHER], "all", "repair"),
    ("changed component", [SHIFT, OTHER], "all", "repair"),
    ("overlap", [BASE, replace(BASE)], "replicate", "repair"),
    ("separate samples", [BASE, OTHER], "replicate", "use"),
    # A disjoint pair exists (blue, red). Combining both alternatives as a
    # group union loses that witness. Keep this miss in the results.
    ("choice before replication", [BASE, OTHER, replace(BASE)], "nested", "use"),
]
