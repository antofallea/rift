"""Immutable logical snapshots backed by one shared decision arena."""

from dataclasses import dataclass, field

from .diagram import Diagram
from .formula import compile_expr


@dataclass(frozen=True)
class Snapshot:
    diagram: Diagram = field(repr=False)
    rules: tuple[tuple[str, int], ...]
    root: int

    @classmethod
    def create(cls, atoms: list[str], rules: dict, *, max_nodes=100_000):
        if not isinstance(atoms, list) or not isinstance(rules, dict):
            raise ValueError("atoms must be an array and rules an object")
        state = cls(Diagram(atoms, max_nodes=max_nodes), (), 1)
        for label, expr in rules.items():
            state = state.assume(label, expr)
        return state

    def assume(self, label: str, expr, value: bool = True):
        if not isinstance(label, str) or not label.strip():
            raise ValueError("a rule needs a nonempty label")
        if type(value) is not bool:
            raise ValueError("an observation must be a boolean")
        if any(name == label for name, _ in self.rules):
            raise ValueError(f"duplicate rule: {label}")
        term = compile_expr(self.diagram, expr)
        if not value:
            term = self.diagram.negate(term)
        return Snapshot(self.diagram, self.rules + ((label, term),),
                        self.diagram.both(self.root, term))

    def retract(self, label: str):
        rules = tuple(item for item in self.rules if item[0] != label)
        if len(rules) == len(self.rules):
            raise ValueError(f"unknown rule: {label}")
        return Snapshot(self.diagram, rules, self._intersect(rules))

    def _intersect(self, rules, root=1):
        for _, term in rules:
            root = self.diagram.both(root, term)
        return root

    @property
    def count(self) -> int:
        return self.diagram.count(self.root)

    def partition(self, expr) -> tuple[int, int]:
        d = self.diagram
        term = compile_expr(d, expr)
        return d.both(self.root, term), d.ite(term, 0, self.root)

    def ask(self, expr, *, explain=False) -> dict:
        yes, no = self.partition(expr)
        if not self.root:
            status = "conflict"
        elif not no:
            status = "true"
        elif not yes:
            status = "false"
        else:
            status = "split"
        result = dict(status=status, worlds=self.count, yes=self.diagram.count(yes),
                      no=self.diagram.count(no))
        if explain:
            if status == "split":
                distance, first, second = self.diagram.closest(yes, no)
                result["distance"] = distance
                result["changes"] = [k for k in first if first[k] != second[k]]
            else:
                first, second = self.diagram.witness(yes), self.diagram.witness(no)
                contrary = compile_expr(self.diagram, expr)
                if status == "true":
                    contrary = self.diagram.negate(contrary)
                result["core"] = self._core(1 if status == "conflict" else contrary)
            result["witnesses"] = {"yes": first, "no": second}
        return result

    def _core(self, contrary):
        """One inclusion-minimal explanation, with ties broken by input order."""
        kept = list(self.rules)
        for i in reversed(range(len(kept))):
            trial = kept[:i] + kept[i + 1:]
            if self._intersect(trial, contrary) == 0:
                kept = trial
        return [label for label, _ in kept]
