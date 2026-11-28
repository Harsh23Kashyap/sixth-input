"""The declared guarded-output-change grammar, not a general Dafny parser."""

import hashlib
import itertools
import json


def node(op, *args):
    return [op, *args]


def evaluate(expr, values):
    if type(expr) in {int, bool}:
        return expr
    op, *args = expr
    if op == "v":
        return values[args[0]]
    a = [evaluate(x, values) for x in args]
    return {
        "eq": lambda: a[0] == a[1],
        "ne": lambda: a[0] != a[1],
        "ge": lambda: a[0] >= a[1],
        "le": lambda: a[0] <= a[1],
        "add": lambda: a[0] + a[1],
        "mul": lambda: a[0] * a[1],
        "mod": lambda: a[0] % a[1],
        "and": lambda: all(a),
        "not": lambda: not a[0],
    }[op]()


def render(expr, names):
    if type(expr) is bool:
        return str(expr).lower()
    if type(expr) is int:
        return str(expr)
    op, *args = expr
    if op == "v":
        return names[args[0]]
    if op == "not":
        return f"!({render(args[0], names)})"
    signs = {
        "eq": "==",
        "ne": "!=",
        "ge": ">=",
        "le": "<=",
        "add": "+",
        "mul": "*",
        "mod": "%",
        "and": "&&",
    }
    return "(" + f" {signs[op]} ".join(render(a, names) for a in args) + ")"


def make_cases(program):
    x, y = node("v", 0), node("v", 1)
    n = len(program["inputs"])
    same = lambda values: node(
        "and", *(node("eq", node("v", i), v) for i, v in enumerate(values))
    )
    not_original = node(
        "and", *(node("not", same(values)) for values in program["initial"])
    )
    singleton = same([37, 29][:n])
    interval = node(
        "and",
        node("ge", x, 40),
        node("le", x, 42),
        *([node("ge", y, 24), node("le", y, 26)] if n == 2 else []),
    )
    modular = node(
        "and",
        node("eq", node("mod", x, 17), 11),
        *([node("eq", node("mod", y, 19), 7)] if n == 2 else []),
    )
    coupled = (
        node("eq", node("mul", x, x), 1681)
        if n == 1
        else node(
            "and",
            node("eq", node("add", node("mul", 3, x), node("mul", 5, y)), 97),
            node("ge", x, 2),
            node("ge", y, 2),
        )
    )
    specifications = [
        ("always", True, True, False),
        ("first", same(program["initial"][0]), True, False),
        ("singleton", singleton, True, True),
        ("interval", interval, True, True),
        ("modular", modular, True, True),
        ("coupled", coupled, True, True),
        ("unchanged", False, False, False),
        ("impossible", node("ne", x, x), False, False),
    ]
    result = []
    for kind, guard, wrong, stress in specifications:
        if stress:
            guard = node("and", guard, not_original)
        result.append(
            {
                "id": f"{program['id']}--{kind}",
                "program": program["id"],
                "family": program["family"],
                "kind": kind,
                "guard": guard,
                "non_equivalent": wrong,
                "stress": stress,
            }
        )
    return result


def legal_domain(program):
    rows = itertools.product(*(range(lo, hi + 1) for lo, hi in program["domain"]))
    return sorted(rows, key=lambda row: (sum(abs(x) for x in row), row))


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def visible_view(program, case, source):
    names = [x["name"] for x in program["inputs"]]
    return {
        "domain": program["domain"],
        "initial": program["initial"],
        "guard": case["guard"],
        "source": source,
        "guard_source": render(case["guard"], names),
    }
