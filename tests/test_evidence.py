from dataclasses import replace
import unittest

from anamnesis import Design, Finding, Retry, assess, resolve


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.given = {"reader": "1", "target": "width"}
        self.plan = Design("precommitted", 8, 9, frozenset(["batch"]), self.given)
        self.fix = Retry({"reader": "2"}, "Repaired a rounding error")

    def test_change_one_premise(self):
        for edits, expected in (({}, "skip"), ({"note": "n"}, "skip"),
                                ({"reader": "2"}, "retry"), ({"reader": "3"}, "repair"),
                                ({"reader": "2", "target": "height"}, "repair")):
            result = assess("failed", self.plan, dict(self.given, **edits), frozenset(), self.fix)
            self.assertEqual(result.action, expected)
        self.assertEqual(assess("failed", self.plan, {"reader": "2"}, frozenset(),
                                self.fix).action, "repair")

    def test_order_overlaps_and_unknowns(self):
        for plan, exposed, action in [
            (self.plan, frozenset(), "use"),
            (self.plan, frozenset(["batch"]), "explore"),
            (self.plan, None, "repair"),
            (replace(self.plan, mode="selected"), frozenset(), "explore"),
            (replace(self.plan, opened=8), frozenset(), "explore"),
            (replace(self.plan, opened=None), frozenset(), "repair"),
        ]:
            self.assertEqual(assess("held", plan, self.given, exposed).action, action)
        self.assertEqual(assess("disputed", self.plan, self.given, None).action, "review")

    def test_only_read_reachable_leaves_once(self):
        seen = []

        def read(key):
            seen.append(key)
            return Finding("use", groups=frozenset([key]))

        steps = {"top": ("all", "a", "b"), "a": ("any", "1", "2"),
                 "b": ("all", "1", "3"), "unused": ("all", "4")}
        self.assertEqual(resolve("top", steps, read)["top"].action, "use")
        self.assertCountEqual(seen, ["1", "2", "3"])

    def test_avoid_counting_the_same_units_twice(self):
        yes = Finding("use", groups=frozenset(["x"]))
        for other, rule, expected in [
            (yes, "replicate", "repair"),
            (Finding("use", groups=frozenset(["y"])), "replicate", "use"),
            (Finding("skip"), "agree", "review"),
            (Finding("skip"), "any", "use"),
            (Finding("repair"), "all", "repair"),
        ]:
            result = resolve("root", {"root": (rule, "a", "b")}, {"a": yes, "b": other}.get)
            self.assertEqual(result["root"].action, expected)
            self.assertEqual(result["b"], other)

    def test_predeclared_pairs(self):
        red = Finding("use", groups=frozenset(["red"]))
        blue = Finding("use", groups=frozenset(["blue"]))
        lookup = {"a": red, "b": blue, "c": red}.get
        broad = {"root": ("replicate", "either", "c"), "either": ("any", "a", "b")}
        pairs = {"root": ("any", "ac", "bc"), "ac": ("replicate", "a", "c"),
                 "bc": ("replicate", "b", "c")}
        self.assertEqual(resolve("root", broad, lookup)["root"].action, "repair")
        out = resolve("root", pairs, lookup)
        self.assertEqual([out[k].action for k in ("ac", "bc", "root")], ["repair", "use", "use"])

    def test_invalid_graph(self):
        for step in (("all", "x"), ("any", "z", "z"), ("replicate", "z"), ("or", "a")):
            with self.assertRaises(ValueError):
                resolve("x", {"x": step}, lambda _: Finding("unavailable"))
        with self.assertRaises(ValueError):
            resolve("x", {}, lambda _: None)
