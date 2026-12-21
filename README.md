# RIFT

<p align="left">
  <a href="https://github.com/antofallea/rift/actions/workflows/checks.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/antofallea/rift/checks.yml?style=for-the-badge&label=CI&logo=githubactions" alt="CI" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/Core_Deps-Zero_(Stdlib)-00c835?style=for-the-badge" alt="Zero Core Dependencies" />
  <img src="https://img.shields.io/badge/Engine-Exact_ROBDD-7c3aed?style=for-the-badge" alt="Exact ROBDD Engine" />
  <a href="https://github.com/antofallea/abyss">
    <img src="https://img.shields.io/badge/Ecosystem-ABYSS_Stack-0ea5e9?style=for-the-badge" alt="ABYSS Stack" />
  </a>
</p>

**What remains true across every explanation consistent with the evidence?**

RIFT compiles a finite set of Boolean hypotheses into a reduced ordered binary
decision diagram. A query returns exact counts, example worlds, and an explanation.
Python 3.11+, standard library at runtime.

## Try it

```sh
python3 -m rift examples/echo.json --explain
python3 -m unittest discover -v
```

Two underwater recorders could be emitting a signal. At most one contains
the archive. In [Echo](examples/echo.json), four of twelve valid assignments
place a copy on the emitter. Every assignment agrees that a signal exists.
The assignments include an unrelated ocean-current variable.

```python
from rift import Snapshot

base = Snapshot.create(["iris", "nox"], {"one sender": {"one": ["iris", "nox"]}})
assert base.ask({"any": ["iris", "nox"]})["status"] == "true"
assert base.ask("iris", explain=True)["changes"] == ["iris", "nox"]
ping = base.assume("ping", "iris", False)
assert ping.ask("nox", explain=True)["core"] == ["one sender", "ping"]
assert ping.retract("ping") == base
```

For an installed CLI, run `python3 -m pip install .` and use `rift FILE`.
The CLI accepts `-` for JSON on stdin. The package distribution is `rift-worlds`.

## Contract

The input has an ordered `atoms` list, named `rules` (all required), and named
`questions`. Expressions are booleans, atom names, or a single operator object.
`not` takes one expression directly. `implies`, `iff`, `xor` take a two-element list.
`all`, `any`, `one` take a nonempty list. `one` means exactly one true operand.

| Status | Meaning | Explanation |
|---|---|---|
| true | All permitted worlds satisfy the query | Sufficient rules |
| false | All permitted worlds refute it | Sufficient rules |
| split | Both answers have witnesses | Globally closest opposing pair by Hamming distance |
| conflict | No permitted worlds | Inconsistent rules |

A core is irreducible under single-rule deletion. Different cores may have
different sizes. The two witnesses describe a logical difference, without any
claim of causality. Counts have no probability interpretation without a prior.

## How it works

The arena interns each (level, low, high) triple and drops nodes whose children
agree. Boolean composition splits on the first relevant variable. Counting
multiplies by two for each skipped level. To find the nearest disagreement,
the solver visits pairs of diagram nodes, charging one for different choices
at the same level. It minimizes over all feasible branch pairs and breaks ties
lexicographically. Snapshots share the arena. Treat handles as local to one
arena and use a separate arena per independent request.

Boolean diagrams can grow exponentially with variable order. The implementation
caps atoms at 160, expression depth at 48, and by default uses up to 100,000
nonterminal nodes and 100,000 witness pairs. Limit failures raise errors.
For trusted small research inputs only. There is no wall-clock deadline.

## Reproduce

`python3 -m benchmarks.scaling` regenerates [structural results](benchmarks/scaling.json)
for a deliberately simple family. The node count includes intermediate nodes.
The test suite checks counts, explanations, and distances against exhaustive
truth tables for 300 generated cases with up to six atoms. These checks cover
correctness on small models and do not estimate real-world data quality.
