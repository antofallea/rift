import unittest

from rift.diagram import Diagram
from rift.formula import compile_expr, loads


class Formula(unittest.TestCase):
    def test_operator_counts(self):
        d = Diagram(list("abc"))
        for op, count in dict(all=1, any=7, one=3).items():
            self.assertEqual(d.count(compile_expr(d, {op: list("abc")})), count)
        for op, count in dict(implies=6, iff=4, xor=4).items():
            self.assertEqual(d.count(compile_expr(d, {op: list("ab")})), count)
        self.assertEqual(d.count(compile_expr(d, {"one": ["a", "a", "b"]})), 2)

    def test_no_silent_coercion(self):
        for bad in [1, {}, "x", {"all": []}, {"or": [True]}, {"iff": [True]}, None]:
            with self.assertRaises(ValueError):
                compile_expr(Diagram([]), bad)
        for invalid in ['{"id":true,"id":false}', 'NaN']:
            with self.assertRaises(ValueError):
                loads(invalid)
