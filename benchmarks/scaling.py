"""Deterministic structural benchmark. Run as python -m benchmarks.scaling."""

import json

from rift import Snapshot


def run(n):
    names = [f"source{i}" for i in range(n)]
    state = Snapshot.create(names, {"source": {"one": names}})
    independent = Snapshot.create(names, {})
    result = state.ask(names[0], explain=True)
    assert independent.count == 2 ** n
    assert (result["worlds"], result["yes"], result["distance"]) == (n, 1, 2)
    return dict(atoms=n, unconstrained=independent.count, exactly_one=state.count,
                allocated_nodes=state.diagram.size, nearest_distance=result["distance"])


if __name__ == "__main__":
    print(json.dumps([run(n) for n in [8, 16, 32, 64, 128, 160]], indent=2))
