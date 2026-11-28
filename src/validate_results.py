"""Independent saved-evidence checker. No production search/native/oracle imports."""

import hashlib
import itertools
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261128
STRONG = ("boundary", "exhaustive", "random")
KINDS = (
    "always",
    "first",
    "singleton",
    "interval",
    "modular",
    "coupled",
    "unchanged",
    "impossible",
)


def load(name):
    return json.loads((ROOT / name).read_text())


def hash_json(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def condition(kind, args, initial):
    first, *rest = args
    if kind == "always":
        return True
    if kind == "first":
        return args == initial[0]
    if kind in ("unchanged", "impossible") or args in initial:
        return False
    if kind == "singleton":
        return first == 37 and (not rest or rest[0] == 29)
    if kind == "interval":
        return first in range(40, 43) and (not rest or rest[0] in range(24, 27))
    if kind == "modular":
        return (first - 11) % 17 == 0 and (not rest or (rest[0] - 7) % 19 == 0)
    if kind == "coupled":
        return (
            abs(first) == 41
            if not rest
            else first >= 2 and rest[0] >= 2 and first * 3 + rest[0] * 5 == 97
        )
    raise AssertionError(kind)


def expression(expr, args):
    if type(expr) in (bool, int):
        return expr
    op, *items = expr
    if op == "v":
        return args[items[0]]
    values = [expression(x, args) for x in items]
    if op == "and":
        return all(values)
    if op == "not":
        return not values[0]
    a, b = values
    if op == "eq":
        return a == b
    if op == "ne":
        return a != b
    if op == "ge":
        return a >= b
    if op == "le":
        return a <= b
    if op == "add":
        return a + b
    if op == "mul":
        return a * b
    if op == "mod":
        return a - b * (a // b)
    raise AssertionError(op)


def guard_text(expr, names):
    if type(expr) in (bool, int):
        return str(expr).lower()
    operation, *children = expr
    if operation == "v":
        return names[children[0]]
    if operation == "not":
        return "!(" + guard_text(children[0], names) + ")"
    sign = {
        "eq": "==",
        "ne": "!=",
        "ge": ">=",
        "le": "<=",
        "add": "+",
        "mul": "*",
        "mod": "%",
        "and": "&&",
    }[operation]
    return "(" + (" " + sign + " ").join(guard_text(x, names) for x in children) + ")"


def native_truth(program, args):
    name = program["family"]
    x, *tail = args
    y = tail[0] if tail else 0
    if name == "abs":
        return [x if x >= 0 else -x]
    if name == "avg":
        return [math.floor((x + y) / 2)]
    if name == "cal_sum":
        return [sum(range(x + 1))]
    if name == "double_quadruple":
        return [x + x, x + x + x + x]
    if name == "integer_square_root":
        n = 0
        while (n + 1) ** 2 <= x:
            n += 1
        return [n]
    if name == "is_even":
        return [(x // 2) * 2 == x]
    if name == "min_of_two":
        return [x if x <= y else y]
    if name == "multi_return":
        return [x + y, x - y]
    if name == "quotient":
        q, r = divmod(x, y)
        return [r, q]
    if name == "return_seven":
        return [7]
    if name == "swap":
        return [y, x]
    if name == "triple":
        return [x + x + x]
    raise AssertionError(name)


def verify_scalar_receipt(program, case, receipt):
    args = receipt["args"]
    expected = native_truth(program, args)
    if case and condition(case["kind"], args, program["initial"]):
        expected[0] = not expected[0] if type(expected[0]) is bool else expected[0] + 1
    assert receipt["outputs"] == expected
    assert list(map(type, receipt["outputs"])) == list(map(type, expected))


def assert_outcome_keys(rows, expected):
    keys = [(r["case"], r["policy"]) for r in rows]
    assert len(keys) == len(set(keys)) == len(expected) and set(keys) == set(expected)


def assert_plan_timing(plan):
    elapsed = plan["elapsed_ms"]
    assert type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed >= 0
    assert plan["deadline_overrun"] == (elapsed > 1000)


def assert_arguments(program, args, bounded):
    assert len(args) == len(program["inputs"]) and all(type(x) is int for x in args)
    assert all(t["type"] != "nat" or x >= 0 for t, x in zip(program["inputs"], args))
    if program["id"] == "cal_sum":
        assert args[0] >= 0
    if program["id"] == "quotient":
        assert args[1] != 0
    if bounded:
        assert all(low <= x <= high for x, (low, high) in zip(args, program["domain"]))


def valid_receipt(req, row, module, exit_code):
    if exit_code != 0 or not isinstance(row, dict):
        return False
    if any(
        row.get(key) != req[key] for key in ("id", "method", "args", "source_digest")
    ):
        return False
    if row.get("compiled_method") != req["method"].replace("_", "__"):
        return False
    if not isinstance(row["args"], list) or any(
        type(x) is not int for x in row["args"]
    ):
        return False
    if row.get("status") != "success" or row.get("module_sha256") != module:
        return False
    if type(row.get("elapsed_ns")) is not int or row["elapsed_ns"] < 0:
        return False
    values = row.get("outputs")
    return (
        isinstance(values, list)
        and len(values) == len(req["types"])
        and all(
            type(x) is (bool if t == "bool" else int) and (t != "nat" or x >= 0)
            for x, t in zip(values, req["types"])
        )
    )


def check_plan(plan, case, program, domain):
    assert_plan_timing(plan)
    initial = program["initial"]
    name = plan["policy"].split("-")[0]
    seed = int(plan["policy"].split("-")[1]) if "-" in plan["policy"] else SEED
    view = {
        "domain": program["domain"],
        "initial": initial,
        "guard": case["guard"],
        "source": (ROOT / program["source"]).read_text(),
        "guard_source": guard_text(
            case["guard"], [x["name"] for x in program["inputs"]]
        ),
    }
    assert plan["view_sha256"] == hash_json(view)
    expected_seed = int(hash_json({"view": view, "seed": seed})[:16], 16)
    assert plan["seed"] == seed and plan["case_seed"] == expected_seed
    points = plan["points"]
    assert len(points) <= 3 and len({tuple(x) for x in points}) == len(points)
    assert all(point not in initial for point in points)
    for point in points:
        assert_arguments(program, point, True)
        assert expression(case["guard"], point) == condition(
            case["kind"], point, initial
        )
    available = [list(x) for x in domain if list(x) not in initial]
    if name == "original":
        assert points == [] and plan["evaluated"] == [] and plan["solver_calls"] == 0
    elif name == "uniform":
        assert points == random.Random(expected_seed).sample(available, 3)
    elif name == "cvc5":
        assert plan["evaluated"] == []
        statuses = plan["solver_statuses"]
        assert plan["solver_calls"] == len(
            [x for x in statuses if x != "deadline-before-call"]
        )
        assert 1 <= len(statuses) <= 4
        if not plan["fallback"]:
            assert all(condition(case["kind"], p, initial) for p in points)
            assert statuses.count("sat") == len(points)
        else:
            assert "sat" not in statuses
            assert points == available[:3]
        if "unsat" in statuses:
            witnesses = [] if plan["fallback"] else points
            assert not any(
                condition(case["kind"], p, initial)
                for p in available
                if p not in witnesses
            )
    else:
        if name == "exhaustive":
            order = available
        elif name == "random":
            order = random.Random(expected_seed).sample(
                available, min(2048, len(available))
            )
        elif name == "boundary":
            integers = [
                int(x)
                for x in re.findall(
                    r"(?<![\w])[-]?\d+\b", view["source"] + "\n" + view["guard_source"]
                )
            ] + [x for p in initial for x in p]
            choices = {-1, 0, 1} | {
                x + offset for x in integers for offset in (-1, 0, 1)
            }
            axes = [
                sorted({lo, hi} | {x for x in choices if lo <= x <= hi})
                for lo, hi in program["domain"]
            ]
            order = [
                list(x)
                for x in sorted(
                    itertools.product(*axes), key=lambda row: (sum(map(abs, row)), row)
                )
                if list(x) not in initial
            ]
        else:
            raise AssertionError(name)
        visited = plan["evaluated"]
        assert len(visited) <= 2048 and visited == order[: len(visited)]
        satisfying = [p for p in visited if condition(case["kind"], p, initial)]
        assert len(satisfying) <= 3
        if len(visited) < min(len(order), 2048) and len(satisfying) < 3:
            assert (
                plan["elapsed_ms"] >= 1000
            ), "An early truncated search lacks deadline evidence"
        if satisfying:
            assert points == satisfying and not plan["fallback"]
        else:
            assert points == available[:3] and plan["fallback"]
    assert plan["deadline_overrun"] == (plan["elapsed_ms"] > 1000)
    assert [row["args"] for row in plan["comparisons"]] == initial + points


def main():
    programs = load("benchmarks/corpus.json")["programs"]
    p_lookup = {p["id"]: p for p in programs}
    cases = load("results/cases.json")["cases"]
    plans = load("results/plans.json")["plans"]
    reqs_data = load("results/requests.json")
    reqs = {r["id"]: r for r in reqs_data["requests"]}
    evidence = load("results/native-receipts.json")
    rows = evidence["receipts"]
    receipts = {r["id"]: r for r in rows}
    result = load("results/study.json")
    assert len(programs) == 17 and len({p["family"] for p in programs}) == 12
    assert len(cases) == 136 and len({c["id"] for c in cases}) == 136
    assert (
        sum(c["stress"] for c in cases) == 68
        and sum(c["non_equivalent"] for c in cases) == 102
    )
    assert len(plans) == 136 * 8 and len(reqs) == len(reqs_data["requests"]) == len(
        rows
    ) == len(receipts)
    expected_policies = {
        "original",
        "boundary",
        "exhaustive",
        "random",
        "cvc5",
        "uniform",
        "random-20261129",
        "random-20261130",
    }
    assert set(p["policy"] for p in plans) == expected_policies
    assert set(reqs) == set(receipts)
    c_lookup = {c["id"]: c for c in cases}
    for program in programs:
        assert (
            hashlib.sha256((ROOT / program["source"]).read_bytes()).hexdigest()
            == program["source_sha256"]
        )
        assert program["requires"] == (
            ["N >= 0"]
            if program["id"] == "cal_sum"
            else ["y != 0"] if program["id"] == "quotient" else []
        )
        expected_family = (
            "swap"
            if program["id"].startswith("swap")
            else "triple" if program["id"].startswith("triple") else program["id"]
        )
        assert program["family"] == expected_family
        assert Counter(
            c["kind"] for c in cases if c["program"] == program["id"]
        ) == Counter(KINDS)
        for point in program["initial"]:
            assert_arguments(program, point, False)
    domains = {
        p["id"]: sorted(
            itertools.product(*(range(a, b + 1) for a, b in p["domain"])),
            key=lambda row: (sum(map(abs, row)), row),
        )
        for p in programs
    }
    for case in cases:
        assert case["family"] == p_lookup[case["program"]]["family"]
        assert case["non_equivalent"] == (
            case["kind"] not in {"unchanged", "impossible"}
        )
        assert case["stress"] == (
            case["kind"] in {"singleton", "interval", "modular", "coupled"}
        )
    expected_outcomes = {}
    policy_ids = set()
    method_cases = {"Case_" + c["id"].replace("--", "_"): c for c in cases}
    for req in reqs.values():
        assert hash_json({k: v for k, v in req.items() if k != "id"}) == req["id"]
        row = receipts[req["id"]]
        assert valid_receipt(
            req, row, evidence["module_sha256"], evidence["process_exit"]
        )
        case = method_cases.get(req["method"])
        p = p_lookup[case["program"]] if case else p_lookup[req["method"][4:]]
        assert_arguments(p, req["args"], False)
        expected_digest = (
            hash_json({"reference": p["source_sha256"], "guard": case["guard"]})
            if case
            else p["source_sha256"]
        )
        assert req["source_digest"] == expected_digest
        assert req["types"] == [x["type"] for x in p["outputs"]]
        if case:
            assert expression(case["guard"], req["args"]) == condition(
                case["kind"], req["args"], p["initial"]
            )
        verify_scalar_receipt(p, case, row)
        assert type(row["elapsed_ns"]) is int and row["elapsed_ns"] >= 0
    for plan in plans:
        case = c_lookup[plan["case"]]
        p = p_lookup[case["program"]]
        check_plan(plan, case, p, domains[p["id"]])
        key = (plan["case"], plan["policy"])
        assert key not in expected_outcomes
        caught, total_ns = False, 0
        for pair in plan["comparisons"]:
            a, b = reqs[pair["reference"]], reqs[pair["candidate"]]
            assert a["args"] == b["args"] == pair["args"]
            assert a["method"] == "Ref_" + p["id"] and b["method"] == "Case_" + case[
                "id"
            ].replace("--", "_")
            caught |= receipts[a["id"]]["outputs"] != receipts[b["id"]]["outputs"]
            total_ns += (
                receipts[a["id"]]["elapsed_ns"] + receipts[b["id"]]["elapsed_ns"]
            )
            policy_ids.update((a["id"], b["id"]))
        expected_outcomes[key] = {
            "caught": caught,
            "charged_comparison_inputs": len(plan["comparisons"]),
            "charged_native_invocations": 2 * len(plan["comparisons"]),
            "search_ms": plan["elapsed_ms"],
            "counterfactual_cached_method_ms": total_ns / 1e6,
        }
    assert sorted(policy_ids) == reqs_data["policy_unique_ids"]
    assert len(reqs_data["oracle_checks"]) == 102
    assert {r["case"] for r in reqs_data["oracle_checks"]} == {
        c["id"] for c in cases if c["non_equivalent"]
    }
    for check in reqs_data["oracle_checks"]:
        case = c_lookup[check["case"]]
        p = p_lookup[case["program"]]
        kind = case["kind"]
        point = (
            p["initial"][0]
            if kind in {"always", "first"}
            else {
                "singleton": [37, 29],
                "interval": [41, 25],
                "modular": [11, 7],
                "coupled": [41] if len(p["inputs"]) == 1 else [4, 17],
            }[kind][: len(p["inputs"])]
        )
        assert check["args"] == point
        assert_arguments(p, check["args"], kind not in {"always", "first"})
        assert (
            reqs[check["reference"]]["args"]
            == reqs[check["candidate"]]["args"]
            == point
        )
        assert reqs[check["reference"]]["method"] == "Ref_" + p["id"]
        assert reqs[check["candidate"]]["method"] == "Case_" + case["id"].replace(
            "--", "_"
        )
        assert (
            receipts[check["reference"]]["outputs"]
            != receipts[check["candidate"]]["outputs"]
        )
    assert_outcome_keys(result["outcomes"], expected_outcomes)
    for row in result["outcomes"]:
        expected = expected_outcomes[(row["case"], row["policy"])]
        for key, value in expected.items():
            assert row[key] == value
    families = sorted({p["family"] for p in programs})
    assert result["family_order"] == families
    rates = {}
    for method, summary in result["methods"].items():
        method_rows = [r for r in result["outcomes"] if r["policy"] == method]
        assert len(method_rows) == 136
        family_rates = []
        for family in families:
            cohort = [
                r
                for r in method_rows
                if c_lookup[r["case"]]["stress"]
                and c_lookup[r["case"]]["family"] == family
            ]
            family_rates.append(sum(r["caught"] for r in cohort) / len(cohort))
        rates[method] = np.array(family_rates)
        assert np.allclose(
            family_rates, summary["stress_family_rates"], atol=1e-15, rtol=0
        )
        assert abs(np.mean(family_rates) - summary["stress_family_mean"]) < 1e-15
        assert summary["false_rejections"] == sum(
            r["caught"]
            for r in method_rows
            if not c_lookup[r["case"]]["non_equivalent"]
        )
        assert summary["stress_caught"] == sum(
            r["caught"] for r in method_rows if c_lookup[r["case"]]["stress"]
        )
        assert summary["non_equivalent_caught"] == sum(
            r["caught"] for r in method_rows if c_lookup[r["case"]]["non_equivalent"]
        )
        assert summary["unresolved"] == 0
        for cost in (
            "charged_comparison_inputs",
            "charged_native_invocations",
            "search_ms",
            "counterfactual_cached_method_ms",
        ):
            assert abs(summary[cost] - sum(r[cost] for r in method_rows)) < 1e-9
    assert result["oracle_errors"] == []
    rng = np.random.default_rng(SEED)
    draws = rng.integers(0, 12, size=(1000, 12))
    boot = result["primary"]["bootstrap"]
    assert boot["seed"] == SEED and boot["draws"] == 1000
    assert draws.tolist() == boot["indices"] and len(boot["differences"]) == 1000
    differences = [
        float(rates["cvc5"][d].mean() - max(rates[m][d].mean() for m in STRONG))
        for d in draws
    ]
    assert np.allclose(differences, boot["differences"], atol=1e-15, rtol=0)
    gain = float(rates["cvc5"].mean() - max(rates[m].mean() for m in STRONG))
    interval = np.quantile(differences, [0.025, 0.975]).tolist()
    assert abs(result["primary"]["gain"] - gain) < 1e-15
    assert np.allclose(result["primary"]["interval95"], interval, atol=1e-15, rtol=0)
    assert (
        result["primary"]["inconclusive"] is False
        and result["primary"]["target"] == 0.1
    )
    assert result["primary"]["target_met"] == (
        gain >= 0.1
        and interval[0] > 0
        and result["methods"]["cvc5"]["false_rejections"] == 0
    )
    assert result["execution"]["unique_native_invocations"] == len(reqs)
    assert result["execution"]["policy_unique_native_requests"] == len(policy_ids)
    assert result["execution"]["oracle_only_unique_requests"] == len(reqs) - len(
        policy_ids
    )
    report = {
        "programs": len(programs),
        "families": len(families),
        "cases": len(cases),
        "policy_plans": len(plans),
        "native_receipts": len(rows),
        "oracle_witnesses": 102,
        "bootstrap_draws": 1000,
        "result": "pass",
        "scope": "Independent scalar/native/search-receipt and aggregate recount; no wall-clock rerun or full Clover pipeline.",
    }
    (ROOT / "results/validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
