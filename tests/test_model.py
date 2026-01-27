import unittest

from rift import Snapshot


class Queries(unittest.TestCase):
    def setUp(self):
        self.base = Snapshot.create(["a", "b", "c"], {"choice": {"one": ["a", "b"]}})

    def test_partial_certainty(self):
        query = self.base.ask({"any": ["a", "b"]})
        self.assertEqual(query, dict(status="true", worlds=4, yes=4, no=0))
        self.assertEqual(self.base.ask({"all": ["a", "b"]})["status"], "false")
        self.assertEqual(self.base.ask("a")["status"], "split")

    def test_contradiction_does_not_prove_everything(self):
        first = self.base.assume("first", "a")
        impossible = first.assume("second", "b")
        self.assertEqual(impossible.ask(True)["status"], "conflict")
        self.assertEqual(impossible.retract("second"), first)
        self.assertEqual(first.count, 2)
        self.assertEqual(self.base.count, 4)
        self.assertEqual(self.base.assume("deny", "a", False).ask("b")["status"], "true")

    def test_unknown_and_duplicate_labels(self):
        with self.assertRaises(ValueError):
            self.base.retract("missing")
        with self.assertRaises(ValueError):
            self.base.assume("choice", "c")
        with self.assertRaises(ValueError):
            self.base.assume("test", "c", 1)

    def test_explanation_and_nearest_opposing_worlds(self):
        result = self.base.ask("b", explain=True)
        self.assertEqual(result["changes"], ["a", "b"])
        self.assertEqual(result["distance"], 2)
        self.assertTrue(result["witnesses"]["yes"]["b"])
        state = self.base.assume("noise", "c").assume("sensor", "a")
        self.assertEqual(state.ask("b", explain=True)["core"], ["choice", "sensor"])
        self.assertEqual(state.ask(True, explain=True)["core"], [])
        conflict = state.assume("bug", "b")
        self.assertEqual(conflict.ask("c", explain=True)["core"], ["choice", "sensor", "bug"])
