"""Input search using visible wrapper guards only; no oracle or case labels."""

import itertools
import math
import random
import re
import time

import cvc5
from cvc5 import Kind

from guards import digest, evaluate

CAP = 2048
EXTRA = 3
DEADLINE_SECONDS = 1.0
SEED = 20261128
POLICIES = ("original", "boundary", "exhaustive", "random", "cvc5", "uniform")


def case_seed(view, seed):
    return int(digest({"view": view, "seed": seed})[:16], 16)


def smt_expression(solver, expr, variables):
    if type(expr) is bool:
        return solver.mkBoolean(expr)
    if type(expr) is int:
        return solver.mkInteger(expr)
    op, *args = expr
    if op == "v":
        return variables[args[0]]
    terms = [smt_expression(solver, x, variables) for x in args]
    if op == "and" and len(terms) == 1:
        return terms[0]
    kinds = {
        "eq": Kind.EQUAL,
        "ne": Kind.DISTINCT,
        "ge": Kind.GEQ,
        "le": Kind.LEQ,
        "add": Kind.ADD,
        "mul": Kind.MULT,
        "mod": Kind.INTS_MODULUS,
        "and": Kind.AND,
        "not": Kind.NOT,
    }
    return solver.mkTerm(kinds[op], *terms)


def boundary_points(view):
    values = {-1, 0, 1}
    text = view["source"] + "\n" + view["guard_source"]
    literals = [int(x) for x in re.findall(r"(?<![\w])[-]?\d+\b", text)]
    literals.extend(x for row in view["initial"] for x in row)
    for x in literals:
        values.update((x - 1, x, x + 1))
    axes = [
        sorted({lo, hi} | {x for x in values if lo <= x <= hi})
        for lo, hi in view["domain"]
    ]
    return sorted(
        itertools.product(*axes), key=lambda row: (sum(abs(x) for x in row), row)
    )


def search(policy, view, domain, seed=SEED):
    """Return a replayable search receipt; the caller supplies no ground truth."""
    start = time.perf_counter_ns()
    original = {tuple(x) for x in view["initial"]}
    available = [point for point in domain if point not in original]
    output = {
        "policy": policy,
        "seed": seed,
        "case_seed": case_seed(view, seed),
        "points": [],
        "evaluated": [],
        "solver_statuses": [],
        "solver_calls": 0,
    }
    if policy == "original":
        output["elapsed_ms"] = (time.perf_counter_ns() - start) / 1e6
        output["deadline_overrun"] = False
        return output
    if policy == "uniform":
        output["points"] = [
            list(x) for x in random.Random(output["case_seed"]).sample(available, EXTRA)
        ]
    elif policy == "cvc5":
        solver = cvc5.Solver()
        solver.setLogic("ALL")
        solver.setOption("produce-models", "true")
        solver.setOption("incremental", "true")
        solver.setOption("seed", str(seed))
        variables = [
            solver.mkConst(solver.getIntegerSort(), f"input_{i}")
            for i in range(len(view["domain"]))
        ]
        for var, (lo, hi) in zip(variables, view["domain"]):
            solver.assertFormula(solver.mkTerm(Kind.GEQ, var, solver.mkInteger(lo)))
            solver.assertFormula(solver.mkTerm(Kind.LEQ, var, solver.mkInteger(hi)))
        solver.assertFormula(smt_expression(solver, view["guard"], variables))

        def block(point):
            equalities = [
                solver.mkTerm(Kind.EQUAL, var, solver.mkInteger(val))
                for var, val in zip(variables, point)
            ]
            equal = (
                equalities[0]
                if len(equalities) == 1
                else solver.mkTerm(Kind.AND, *equalities)
            )
            solver.assertFormula(solver.mkTerm(Kind.NOT, equal))

        for point in original:
            block(point)
        while len(output["points"]) < EXTRA:
            remaining = DEADLINE_SECONDS - (time.perf_counter_ns() - start) / 1e9
            if remaining <= 0:
                output["solver_statuses"].append("deadline-before-call")
                break
            solver.setOption("tlimit-per", str(max(1, math.floor(remaining * 1000))))
            answer = solver.checkSat()
            output["solver_calls"] += 1
            output["solver_statuses"].append(str(answer))
            if not answer.isSat():
                break
            point = tuple(
                int(solver.getValue(var).getIntegerValue()) for var in variables
            )
            assert (
                point not in original
                and point in domain
                and evaluate(view["guard"], point)
            )
            assert list(point) not in output["points"]
            output["points"].append(list(point))
            block(point)
    else:
        if policy == "boundary":
            points = boundary_points(view)
        elif policy == "exhaustive":
            points = domain
        elif policy == "random":
            points = random.Random(output["case_seed"]).sample(
                available, min(CAP, len(available))
            )
        else:
            raise ValueError(policy)
        for point in points:
            if point in original:
                continue
            if (
                len(output["evaluated"]) >= CAP
                or time.perf_counter_ns() - start >= DEADLINE_SECONDS * 1e9
            ):
                break
            output["evaluated"].append(list(point))
            if evaluate(view["guard"], point):
                output["points"].append(list(point))
                if len(output["points"]) == EXTRA:
                    break
    if not output["points"]:
        output["points"] = [list(x) for x in available[:EXTRA]]
        output["fallback"] = True
    else:
        output["fallback"] = False
    output["elapsed_ms"] = (time.perf_counter_ns() - start) / 1e6
    output["deadline_overrun"] = output["elapsed_ms"] > DEADLINE_SECONDS * 1000
    assert len(output["points"]) <= EXTRA
    assert len({tuple(x) for x in output["points"]}) == len(output["points"])
    assert not original.intersection(map(tuple, output["points"]))
    return output
