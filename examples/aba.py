"""A changes to B and back to A. Which request did the worker finish?"""
from anamnesis import Change, project

history = [
    Change("experiment", "run", f"m{i}", i, 0, "owner", "set", text)
    for i, text in enumerate(["Run A", "Run B", "Run A"], start=1)
]
old = project("experiment", history, before=2)
new = project("experiment", history)
assert old.terms[0].text == new.terms[0].text
assert not old.derive(["run"]).current(new)


def report(target):
    done = Change("experiment", "run", "m4", 4, 0, "worker", "report",
                  "A finished", target=target)
    view = project("experiment", history + [done])
    reports = [term.sources for term in view.reports]
    retired = [term.sources for term in view.retired if term.kind == "report"]
    print(target or "unlinked", "current", reports, "retired", retired)
    return bool(reports), bool(retired)


# Only the request ID changes. Without it the report remains an observation.
old_result = report("m1")
new_result = report("m3")
unlinked = report("")
assert old_result == (False, True)
assert new_result == (True, False)
assert unlinked == (True, False)
print("ABA CHECK PASSED")
