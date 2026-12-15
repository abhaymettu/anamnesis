from dataclasses import replace
import unittest

from anamnesis import Change, project


def row(n, kind, text, *, actor="owner", field="fold", target=""):
    return Change("brochure", field, str(n), n, 0, actor, kind, text, target)


class ReplayTests(unittest.TestCase):
    def test_accept_source_and_correction(self):
        offer = row(1, "propose", "Fold in thirds", actor="assistant")
        yes = row(2, "confirm", "Yes", target="1")
        later = row(3, "set", "Fold in half")
        rows = [later, yes, offer, offer]
        earlier = project("brochure", rows, before=3)
        self.assertEqual(earlier.terms[0].sources, ("1", "2"))
        self.assertEqual(earlier.terms[0].text, "Fold in thirds")
        now = project("brochure", rows)
        self.assertEqual(now.retired, earlier.terms)
        self.assertEqual(now.terms[0].sources, ("3",))
        self.assertFalse(earlier.derive().current(now))
        self.assertEqual(rows[2], offer)

    def test_stale_yes_and_conflicting_actor(self):
        rows = [row(1, "propose", "Print", actor="assistant"),
                row(2, "set", "Draft"), row(3, "confirm", "Yes", target="1"),
                row(4, "set", "Publish", actor="tool")]
        current = project("brochure", rows)
        self.assertEqual(current.unresolved, ("3", "4"))
        self.assertEqual([t.text for t in current.terms], ["Draft"])
        self.assertFalse(project("brochure", rows[:2]).derive().current(current))

    def test_release_requires_target(self):
        rows = [row(1, "hold", "Wait"), row(2, "quote", "Go"),
                row(3, "propose", "Go", actor="worker"), row(4, "confirm", "Yes", target="3"),
                row(5, "release", "Go", target="2")]
        current = project("brochure", rows)
        self.assertEqual(current.terms[0].kind, "hold")
        self.assertEqual(current.unresolved, ("4", "5"))
        released = project("brochure", rows + [row(6, "release", "Go", target="1")])
        self.assertEqual(released.terms[0].sources, ("1", "6"))

    def test_withdrawn_permission_and_late_report(self):
        rows = [row(1, "permission", "Proof only"), row(2, "withdraw", "Stop"),
                row(3, "report", "Done", actor="worker", target="1")]
        current = project("brochure", rows)
        self.assertEqual([t.kind for t in current.terms], ["withdraw"])
        self.assertEqual([t.kind for t in current.retired], ["permission", "report"])
        self.assertFalse(current.reports)

    def test_local_change_and_new_field(self):
        first = row(1, "set", "Half")
        old = project("brochure", [first])
        new = project("brochure", [first, row(2, "hold", "Wait", field="print")])
        self.assertTrue(old.derive(["fold"]).current(new))
        self.assertFalse(old.derive(["print"]).current(new))
        self.assertFalse(old.derive().current(new))
        other = project("book", [replace(first, item="book")])
        self.assertFalse(old.derive(["fold"]).current(other))
        self.assertFalse(project("book", [first]).terms)

    def test_no_false_merge(self):
        event = row(1, "set", "Half")
        for conflict in (replace(event, text="Thirds"), replace(event, ref="other"),
                         replace(event, actor="worker"), replace(event, sequence=1)):
            with self.assertRaises(ValueError):
                project("brochure", [event, conflict])

    def test_missing_link_is_a_limit(self):
        rows = [row(1, "set", "Half"), row(2, "set", "Thirds"),
                row(3, "report", "Half ready", actor="worker")]
        self.assertEqual(project("brochure", rows).reports[0].text, "Half ready")
        self.assertFalse(project("brochure", rows[:2] + [replace(rows[2], target="1")]).reports)
