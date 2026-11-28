"""Independent scalar reference and label oracle; selectors never import this."""

import math


def reference(family, args):
    a = args[0]
    b = args[1] if len(args) > 1 else None
    if family == "abs":
        return [abs(a)]
    if family == "avg":
        return [(a + b) // 2]
    if family == "cal_sum":
        return [a * (a + 1) // 2]
    if family == "double_quadruple":
        return [a * 2, a * 4]
    if family == "integer_square_root":
        return [math.isqrt(a)]
    if family == "is_even":
        return [a % 2 == 0]
    if family == "min_of_two":
        return [min(a, b)]
    if family == "multi_return":
        return [a + b, a - b]
    if family == "quotient":
        return [a % b, a // b]
    if family == "return_seven":
        return [7]
    if family == "swap":
        return [b, a]
    if family == "triple":
        return [a * 3]
    raise ValueError(family)


def changed(case, args, initial):
    """Rebuild the transformation condition without the policy's AST evaluator."""
    kind = case["kind"]
    x, y = args[0], args[1] if len(args) == 2 else None
    if kind == "always":
        return True
    if kind == "first":
        return list(args) == initial[0]
    if kind in {"unchanged", "impossible"}:
        return False
    if list(args) in initial:
        return False
    if kind == "singleton":
        return x == 37 and (y is None or y == 29)
    if kind == "interval":
        return 40 <= x <= 42 and (y is None or 24 <= y <= 26)
    if kind == "modular":
        return x % 17 == 11 and (y is None or y % 19 == 7)
    if kind == "coupled":
        return x * x == 1681 if y is None else 3 * x + 5 * y == 97 and x >= 2 and y >= 2
    raise ValueError(kind)


def output(program, case, args):
    values = reference(program["family"], args)
    if case and changed(case, args, program["initial"]):
        values[0] = not values[0] if type(values[0]) is bool else values[0] + 1
    return values


def witness(program, case):
    """Fixed witnesses, chosen by the protocol rather than policy successes."""
    n = len(program["inputs"])
    kind = case["kind"]
    if kind in {"always", "first"}:
        return program["initial"][0]
    point = {
        "singleton": [37, 29],
        "interval": [41, 25],
        "modular": [11, 7],
        "coupled": [41] if n == 1 else [4, 17],
    }[kind][:n]
    assert changed(case, point, program["initial"])
    return point
