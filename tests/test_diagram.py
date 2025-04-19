import unittest

from rift.diagram import Diagram, LimitExceeded


class Diagrams(unittest.TestCase):
    def test_equivalent_formulas_share_one_handle(self):
        d = Diagram(["a", "b", "c"])
        a, b, c = map(d.atom, d.names)
        self.assertEqual(d.both(a, b), d.both(b, a))
        self.assertEqual(d.ite(a, c, c), c)
        self.assertEqual(d.both(a, d.negate(a)), 0)
        self.assertEqual(d.negate(d.negate(b)), b)

    def test_bad_atom_and_limits(self):
        with self.assertRaises(ValueError):
            Diagram(["x", "x"])
        d = Diagram(["x", "y"], max_nodes=1)
        self.assertEqual(d.atom("x"), d.atom("x"))
        with self.assertRaises(LimitExceeded):
            d.atom("y")
        with self.assertRaises(ValueError):
            d.atom("z")

    def test_skipped_levels_and_empty_world(self):
        d = Diagram(["a", "b", "c", "d", "e"])
        ref = d.ite(d.atom("b"), 1, d.atom("d"))
        self.assertEqual(d.count(ref), 24)
        self.assertEqual(d.count(d.negate(ref)), 8)
        self.assertEqual(d.witness(ref), dict(a=False, b=False, c=False, d=True, e=False))
        self.assertIsNone(d.witness(0))
        self.assertEqual(Diagram([]).count(1), 1)
        self.assertEqual(Diagram([str(i) for i in range(120)]).count(1), 2**120)
