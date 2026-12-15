"""Deterministic comparison. No service, data downloads or model calls."""
from dataclasses import asdict
import json
import re
from statistics import median
from sys import argv
from time import perf_counter_ns

from anamnesis import Finding, assess, project, resolve
from edits import CHECKS, EVENTS
from studies import CASES

EDIT_ARMS = ("frozen", "last6", "rank6", "last_per_field", "replay")
STUDY_ARMS = ("status", "conditions", "scope")


def edit(arm, item, cutoff, query):
    seen = [e for e in EVENTS if e.item == item and e.time < cutoff]
    if arm == "frozen":
        seen = [e for e in seen if e.time <= 9]
    elif arm == "last6":
        seen = seen[-6:]
    elif arm == "rank6":
        words = set(re.findall(r"\w+", query.lower()))

        def rank(e):
            body = set(re.findall(r"\w+", (e.field + " " + e.text).lower()))
            return len(words & body), e.time

        seen = sorted(seen, key=rank, reverse=True)[:6]
    elif arm == "last_per_field":
        heads = {e.field: e for e in seen if e.actor == "owner" and e.kind != "quote"}
        refs = {e.ref for e in heads.values()} | {e.target for e in heads.values()}
        seen = [e for e in seen if e.ref in refs]
    view = project(item, seen, before=cutoff)
    return {t.field: (t.kind, t.text, t.sources) for t in view.terms}, seen


def study(arm, records, rule):
    def read(key):
        r = records[int(key)]
        if arm == "scope":
            return assess(r.balance, r.design, r.given, r.exposed, r.retry)
        if r.balance == "disputed":
            return Finding("review")
        if arm == "conditions" and any(r.given.get(k) != v for k, v in r.design.conditions.items()):
            return Finding("repair")
        return Finding({"held": "use", "failed": "skip"}.get(r.balance, "repair"),
                       groups=r.design.groups)

    if not rule:
        return read("0").action
    if rule == "nested":
        steps = {"root": ("replicate", "choice", "2"), "choice": ("any", "0", "1")}
    else:
        steps = {"root": (rule, *map(str, range(len(records))))}
    return resolve("root", steps, read)["root"].action


def results():
    out = {"edits": {}, "studies": {}}
    for arm in EDIT_ARMS:
        rows = []
        for item, cutoff, query, expected in CHECKS:
            actual, selected = edit(arm, item, cutoff, query)
            wanted = {k for k, v in expected.items() if actual.get(k) != v}
            extra = {k for k, v in actual.items() if expected.get(k) != v}
            stale = any(v[0] == "permission" for k, v in actual.items() if k in extra)
            size = len(json.dumps([asdict(e) for e in selected], separators=(",", ":")).encode())
            rows.append(dict(item=item, cutoff=cutoff, expected=expected, actual=actual,
                             lost=sorted(wanted), extra=sorted(extra), stale_permission=stale,
                             selected=len(selected), size=size))
        out["edits"][arm] = rows
    for arm in STUDY_ARMS:
        out["studies"][arm] = [dict(case=case, expected=gold, actual=study(arm, records, rule))
                               for case, records, rule, gold in CASES]
    return out


def micros(call, inputs):
    # All arms have already run once. Time selection and evaluation, excluding scoring.
    samples = []
    for _ in range(31):
        start = perf_counter_ns()
        for args in inputs:
            call(*args)
        samples.append((perf_counter_ns() - start) / 1000 / len(inputs))
    return round(median(samples), 1)


def main():
    data = results()
    if "--json" in argv:
        print(json.dumps(data, sort_keys=True))
        return
    print("edits  exact  lost  extra  stale_permission  events  bytes  us/case")
    for arm, rows in data["edits"].items():
        latency = micros(edit, [(arm, *c[:3]) for c in CHECKS])
        print(arm, sum(r["actual"] == r["expected"] for r in rows),
              sum(len(r["lost"]) for r in rows), sum(len(r["extra"]) for r in rows),
              sum(r["stale_permission"] for r in rows),
              sum(r["selected"] for r in rows), sum(r["size"] for r in rows), latency)
    print("studies  exact  false_use  missed_use  missed_retry  spurious_retry  us/case")
    for arm, rows in data["studies"].items():
        latency = micros(study, [(arm, c[1], c[2]) for c in CASES])
        errors = [r for r in rows if r["actual"] != r["expected"]]
        print(arm, len(rows) - len(errors),
              sum(r["actual"] == "use" for r in errors),
              sum(r["expected"] == "use" for r in errors),
              sum(r["expected"] == "retry" for r in errors),
              sum(r["actual"] == "retry" for r in errors), latency)
        for r in errors:
            print(" ", r["case"], r["expected"], "->", r["actual"])


if __name__ == "__main__":
    main()
