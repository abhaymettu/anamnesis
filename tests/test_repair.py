import unittest
from dataclasses import replace

from anamnesis import Change, Finding, Reading, project, resolve, track


def sample(label):
    return Finding("use", groups=frozenset([label]))


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.raw = {"a": b"R", "b": b"R", "c": b"C"}
        self.labels = {"a": "R", "b": "B", "c": "C"}
        self.steps = {"effect": ("any", "pair", "c"), "pair": ("replicate", "a", "b"),
                      "elsewhere": ("all", "unseen")}
        self.before = track("effect", self.steps, lambda k: Reading.capture(
            k, self.raw[k], sample(self.labels[k])))
        self.check = self.before.challenge("b", "contradiction", "event-1")

    def test_same_bytes_wrong_cohort_independent_route_survives(self):
        opened = []

        def reopen(ref):
            opened.append(ref)
            return self.raw[ref]

        after = self.before.repair(self.check, reopen, lambda k, data: sample(data.decode()))
        self.assertEqual(opened, ["b"])
        self.assertEqual(self.before.findings["pair"].action, "use")
        self.assertEqual(after.findings["pair"].action, "repair")
        self.assertEqual(after.findings["effect"], sample("C"))
        self.assertIs(self.before.findings["c"], after.findings["c"])
        self.assertEqual(after.history[0].status, "corrected")
        self.assertEqual(after.history[0].changed, ("b", "pair", "effect"))
        self.assertEqual(after.history[0].challenge.before, sample("B"))
        self.assertIs(after.readings, self.before.readings)
        self.assertEqual(after.readings["b"].finding, sample("B"))
        self.assertEqual(after.findings, resolve("effect", self.steps, lambda k: sample(self.raw[k].decode())))

    def test_replay_and_repeated_correction(self):
        fixed = self.before.repair(self.check, self.raw.get, lambda k, data: sample("R"))
        duplicate = fixed.challenge("b", "contradiction", "event-1")
        self.assertIs(fixed.repair(duplicate, self.fail, self.fail), fixed)
        again = fixed.challenge("b", "correction", "event-2")
        newer = fixed.repair(again, self.raw.get, lambda k, data: sample("R"))
        self.assertEqual(newer.history[-1].status, "confirmed")
        self.assertEqual(newer.history[-1].rechecked, ("b",))
        self.assertEqual(newer.history[-1].changed, ())
        self.assertIs(newer.repair(self.check, self.fail, self.fail), newer)
        self.assertRaises(ValueError, newer.challenge, "a", "contradiction", "event-1")
        self.assertRaises(ValueError, newer.challenge, "b", "failed_reuse", "event-1")

    def test_missing_and_changed_evidence_never_reach_verifier(self):
        for raw, status, action in [(None, "missing", "unavailable"), (b"Q", "changed", "repair")]:
            after = self.before.repair(self.check, lambda ref: raw, self.fail)
            self.assertEqual(after.history[-1].status, status)
            self.assertEqual(after.findings["b"].action, action)
            self.assertEqual(after.findings["pair"].action, "repair")
            self.assertEqual(after.findings["effect"], sample("C"))
            restored = after.repair(after.challenge("b", "correction", "recovered"),
                                    self.raw.get, lambda k, b: sample(b.decode()))
            self.assertEqual(restored.findings["b"], sample("R"))

    def test_ambiguous_reuse_requires_review_and_cannot_release_a_hold(self):
        decision = Change("trial", "publish", "h", 1, 1, "owner", "hold", "wait")
        hold = project("trial", [decision])
        binding = hold.derive(["publish"])
        issue = self.before.challenge("b", "failed_reuse", "open")
        after = self.before.repair(issue, self.raw.get, lambda k, b: None)
        self.assertEqual(after.history[0].status, "unresolved")
        self.assertEqual(after.findings["pair"].action, "review")
        self.assertEqual(after.findings["effect"], sample("C"))
        report = Change("trial", "effect", "r", 2, 2, "worker", "report", after.findings["effect"].action)
        revised = project("trial", [decision, report])
        self.assertEqual(revised.reports[0].text, "use")
        self.assertTrue(binding.current(revised))
        self.assertEqual(revised.terms[0].kind, "hold")

    def test_delayed_review_cannot_override_later_return_to_same_label(self):
        stale = self.before.challenge("b", "correction", "late")
        state = self.before
        for i, label in enumerate(["R", "B"]):
            issue = state.challenge("b", "correction", str(i))
            state = state.repair(issue, self.raw.get, lambda k, b: sample(label))
        self.assertEqual(state.findings, self.before.findings)
        self.assertRaises(ValueError, state.repair, stale, self.fail, self.fail)
        self.assertEqual(len(state.history), 2)

    def test_concurrent_unrelated_incident_can_still_be_checked(self):
        other = self.before.challenge("c", "failed_reuse", "other")
        fixed = self.before.repair(self.check, self.raw.get, lambda k, b: sample("R"))
        newer = fixed.repair(other, self.raw.get, lambda k, b: None)
        self.assertEqual(newer.findings["effect"].action, "review")
        self.assertEqual(newer.history[-1].rechecked, ("c", "effect"))
        self.assertIs(newer.findings["pair"], fixed.findings["pair"])

    def test_stop_when_parent_stays_the_same(self):
        steps = {"top": ("all", "route"), "route": ("any", "backup", "shaky")}
        state = track("top", steps, lambda k: Reading.capture(k, b"x", Finding("use")))
        issue = state.challenge("shaky", "failed_reuse", "check")
        after = state.repair(issue, lambda ref: b"x", lambda k, b: None)
        self.assertEqual(after.history[0].rechecked, ("shaky", "route"))
        self.assertEqual(after.history[0].changed, ("shaky",))
        self.assertIs(after.findings["top"], state.findings["top"])

    def test_multiple_paths_recombine_once_in_dependency_order(self):
        steps = {"top": ("all", "short", "long", "raw"), "short": ("all", "raw"),
                 "middle": ("all", "raw"), "long": ("all", "middle")}
        state = track("top", steps, lambda k: Reading.capture(k, b"x", Finding("use")))
        issue = state.challenge("raw", "correction", "one")
        steps.clear()
        after = state.repair(issue, lambda ref: b"x", lambda k, b: Finding("skip"))
        self.assertEqual(after.history[0].rechecked, ("raw", "short", "middle", "long", "top"))
        self.assertEqual(after.findings["top"].action, "skip")

    def test_reject_unbound_inputs_and_conflicting_identity(self):
        self.assertRaises(ValueError, self.before.challenge, "pair", "correction", "x")
        self.assertRaises(ValueError, self.before.challenge, "b", "guess", "x")
        self.assertRaises(ValueError, self.before.challenge, "b", "correction", " ")
        other = replace(self.check, original=Reading.capture("different", b"R", sample("B")))
        self.assertRaises(ValueError, self.before.repair, other, self.fail, self.fail)
        self.assertRaises(ValueError, self.before.repair, self.check, lambda k: "R", self.fail)
        self.assertRaises(ValueError, self.before.repair, self.check, self.raw.get, lambda k, b: True)
        self.assertRaises(ValueError, track, "x", {}, lambda k: sample("R"))
        self.assertRaises(ValueError, Reading.capture, "x", b"x", Finding("use", ["mutable"]))
        self.assertRaises(ValueError, Reading, "x", "bad digest", Finding("use"))
        with self.assertRaises(TypeError):
            self.before.findings["a"] = sample("new")

    def test_callback_error_does_not_commit_a_success(self):
        def offline(ref):
            raise OSError("offline")

        self.assertRaises(OSError, self.before.repair, self.check, offline, self.fail)
        self.assertFalse(self.before.history)
        self.assertEqual(self.before.findings["pair"].action, "use")
