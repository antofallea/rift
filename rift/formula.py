"""Safe, closed JSON expression language for RIFT models."""

import json

from .diagram import Diagram


def loads(text: str):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    def invalid(value):
        raise ValueError(f"invalid JSON number {value}")

    return json.loads(text, object_pairs_hook=unique, parse_constant=invalid)


def compile_expr(d: Diagram, expr, depth=0) -> int:
    if depth > 48:
        raise ValueError("expression nesting limit exceeded")
    if type(expr) is bool:
        return int(expr)
    if isinstance(expr, str):
        return d.atom(expr)
    if not isinstance(expr, dict) or len(expr) != 1:
        raise ValueError("expected an atom, a boolean or a single operator")
    op, args = next(iter(expr.items()))
    if op == "not":
        return d.negate(compile_expr(d, args, depth + 1))
    if op not in {"all", "any", "one", "implies", "iff", "xor"}:
        raise ValueError(f"unknown operator {op!r}")
    if not isinstance(args, list) or not args:
        raise ValueError(f"{op} expects a nonempty list")
    if op in {"implies", "iff", "xor"} and len(args) != 2:
        raise ValueError(f"{op} requires two operands")
    terms = [compile_expr(d, arg, depth + 1) for arg in args]
    if op == "implies":
        return d.ite(terms[0], terms[1], 1)
    if op == "iff":
        return d.ite(terms[0], terms[1], d.negate(terms[1]))
    if op == "xor":
        return d.ite(terms[0], d.negate(terms[1]), terms[1])
    # Fold right so ordered lists reuse suffixes in the diagram.
    result = int(op == "all")
    none = 1
    for term in reversed(terms):
        if op == "all":
            result = d.both(term, result)
        elif op == "any":
            result = d.ite(term, 1, result)
        else:
            result = d.ite(term, none, result)
            none = d.ite(term, 0, none)
    return result
