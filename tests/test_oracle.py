"""Independent truth-table oracle. Small cases only."""

import itertools
import random
import unittest

from rift import Snapshot


def evaluate(expr, world):
    if isinstance(expr, str):
        return world[expr]
    if type(expr) is bool:
        return expr
    op, args = next(iter(expr.items()))
    if op == "not":
        return not evaluate(args, world)
    bits = [evaluate(item, world) for item in args]
    if op == "all":
        return all(bits)
    if op == "any":
        return any(bits)
    if op == "one":
        return sum(bits) == 1
    x, y = bits
    return {"iff": x == y, "xor": x != y, "implies": not x or y}[op]


def formula(rng, atoms, depth=3):
    if not depth or rng.random() < 0.3:
        return rng.choice(atoms + [True, False])
    op = rng.choice(["not", "any", "all", "xor", "one", "iff", "implies"])
    if op == "not":
        return {op: formula(rng, atoms, depth - 1)}
    n = rng.randint(1, 4) if op in ("all", "any", "one") else 2
    return {op: [formula(rng, atoms, depth - 1) for _ in range(n)]}


class Oracle(unittest.TestCase):
    def test_seeded_truth_tables(self):
        rng = random.Random(4201)
        for case in range(300):
            atoms = list("abcdef")[:rng.randint(1, 6)]
            rules = {str(i): formula(rng, atoms) for i in range(rng.randrange(5))}
            goal = formula(rng, atoms)
            actual = Snapshot.create(atoms, rules).ask(goal, explain=True)
            worlds = [dict(zip(atoms, bits)) for bits in
                      itertools.product([False, True], repeat=len(atoms))]

            def answers(labels):
                allowed = [w for w in worlds if all(evaluate(rules[k], w) for k in labels)]
                return ([w for w in allowed if evaluate(goal, w)],
                        [w for w in allowed if not evaluate(goal, w)])

            yes, no = answers(rules)
            self.assertEqual((len(yes), len(no)), (actual["yes"], actual["no"]), case)
            for key, group in [("yes", yes), ("no", no)]:
                self.assertIn(actual["witnesses"][key], group or [None])
            if yes and no:
                gap = min(sum(y[k] != n[k] for k in atoms) for y in yes for n in no)
                self.assertEqual(actual["distance"], gap, case)
            else:
                def proves(labels):
                    a, b = answers(labels)
                    return (bool(a), bool(b)) == (bool(yes), bool(no))

                core = set(actual["core"])
                self.assertTrue(proves(core))
                self.assertFalse(any(proves(core - {k}) for k in core))
