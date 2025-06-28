"""Reduced ordered binary decision diagrams. Handles are local to one arena."""

from collections.abc import Iterable
from typing import NamedTuple


class LimitExceeded(RuntimeError):
    """The exact operation could not complete within a configured limit."""


class Node(NamedTuple):
    level: int
    low: int
    high: int


class Diagram:
    """Append-only arena. Handles 0 and 1 denote false and true respectively."""

    def __init__(self, names: Iterable[str], *, max_nodes: int = 100_000):
        if isinstance(names, str):
            raise ValueError("expected an ordered collection of atom names")
        self.names = tuple(names)
        if len(self.names) > 160 or any(
            not isinstance(n, str) or not n.strip() for n in self.names
        ):
            raise ValueError("expected up to 160 nonempty atom names")
        self.order = {name: i for i, name in enumerate(self.names)}
        if len(self.order) != len(self.names):
            raise ValueError("duplicate atom")
        self.max_nodes = max_nodes
        end = len(self.names)
        self._nodes = [Node(end, 0, 0), Node(end, 1, 1)]
        self._unique: dict[Node, int] = {}
        self._memo: dict[tuple[int, int, int], int] = {}

    @property
    def size(self) -> int:
        return len(self._unique)

    def _intern(self, level: int, low: int, high: int) -> int:
        if low == high:
            return low
        node = Node(level, low, high)
        if node in self._unique:
            return self._unique[node]
        if self.size >= self.max_nodes:
            raise LimitExceeded("decision node limit exceeded")
        ref = len(self._nodes)
        self._nodes.append(node)
        self._unique[node] = ref
        return ref

    def atom(self, name: str) -> int:
        if name not in self.order:
            raise ValueError(f"unknown atom {name!r}")
        return self._intern(self.order[name], 0, 1)

    def _branch(self, ref: int, level: int) -> tuple[int, int]:
        node = self._nodes[ref]
        return (node.low, node.high) if node.level == level else (ref, ref)

    def ite(self, test: int, yes: int, no: int) -> int:
        """Canonical if-then-else by splitting on the earliest relevant variable."""
        if test == 1 or yes == no:
            return yes
        if test == 0:
            return no
        if yes == 1 and no == 0:
            return test
        key = (test, yes, no)
        if key in self._memo:
            return self._memo[key]
        level = min(self._nodes[ref].level for ref in key)
        a, b = self._branch(test, level)
        c, d = self._branch(yes, level)
        e, f = self._branch(no, level)
        result = self._intern(level, self.ite(a, c, e), self.ite(b, d, f))
        if len(self._memo) >= self.max_nodes * 4:
            raise LimitExceeded("operation cache limit exceeded")
        self._memo[key] = result
        return result

    def both(self, a: int, b: int) -> int:
        return self.ite(a, b, 0)

    def negate(self, a: int) -> int:
        return self.ite(a, 0, 1)

    def count(self, ref: int) -> int:
        """Count all assignments, including variables skipped by reduction."""
        memo: dict[int, int] = {0: 0, 1: 1}

        def visit(root: int, start: int) -> int:
            level, low, high = self._nodes[root]
            if root not in memo:
                memo[root] = visit(low, level + 1) + visit(high, level + 1)
            return memo[root] << (level - start)

        return visit(ref, 0)

    def witness(self, ref: int) -> dict[str, bool] | None:
        """Return the lexicographically first satisfying assignment, false first."""
        if ref == 0:
            return None
        values = dict.fromkeys(self.names, False)
        while ref != 1:
            level, low, high = self._nodes[ref]
            values[self.names[level]] = not low
            ref = low or high
        return values

    def closest(self, left: int, right: int, *, max_pairs: int = 100_000):
        """Minimize Hamming distance across two *sets* of assignments."""
        if not left or not right:
            return None
        memo = {(1, 1): (0, 0, 0)}

        def solve(a, b):
            if (a, b) in memo:
                return memo[a, b]
            level = min(self._nodes[a].level, self._nodes[b].level)
            bit = 1 << (len(self.names) - level - 1)
            candidates = []
            for x, u in enumerate(self._branch(a, level)):
                for y, v in enumerate(self._branch(b, level)):
                    if u and v:
                        diff, first, second = solve(u, v)
                        candidates.append((diff + (x != y), first | x * bit, second | y * bit))
            if len(memo) >= max_pairs:
                raise LimitExceeded("witness pair limit exceeded")
            memo[a, b] = min(candidates)
            return memo[a, b]

        def unpack(mask):
            return {
                name: bool(mask & (1 << (len(self.names) - i - 1)))
                for i, name in enumerate(self.names)
            }

        distance, first, second = solve(left, right)
        return distance, unpack(first), unpack(second)
