"""Run frozen input searches, then evaluate their requests using native outputs."""

import argparse
import hashlib
import importlib.metadata
import json
import platform
import time
from pathlib import Path

import numpy as np

from guards import digest, legal_domain, make_cases, visible_view
from freeze import reserve_run, verify as verify_freeze
from native import compile_module, execute_requests, request, validate_receipt
from oracle import output as oracle_output, witness
from search import POLICIES, SEED, search

ROOT = Path(__file__).resolve().parents[1]
STRONG = ("boundary", "exhaustive", "random")


def write(name, value):
    path = ROOT / "results" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n")


def summarize(outcomes, cases):
    info = {c["id"]: c for c in cases}
    families = sorted({c["family"] for c in cases})
    by_policy = {}
    for policy in sorted({r["policy"] for r in outcomes}):
        rows = [r for r in outcomes if r["policy"] == policy]
        per_family = []
        for family in families:
            cohort = [
                r
                for r in rows
                if info[r["case"]]["stress"] and info[r["case"]]["family"] == family
            ]
            per_family.append(
                None
                if any(r["caught"] is None for r in cohort)
                else sum(r["caught"] for r in cohort) / len(cohort)
            )
        by_policy[policy] = {
            "stress_family_rates": per_family,
            "stress_family_mean": (
                None if None in per_family else sum(per_family) / len(per_family)
            ),
            "stress_caught": sum(
                r["caught"] is True for r in rows if info[r["case"]]["stress"]
            ),
            "non_equivalent_caught": sum(
                r["caught"] is True for r in rows if info[r["case"]]["non_equivalent"]
            ),
            "false_rejections": sum(
                r["caught"] is True
                for r in rows
                if not info[r["case"]]["non_equivalent"]
            ),
            "unresolved": sum(r["caught"] is None for r in rows),
            "charged_comparison_inputs": sum(
                r["charged_comparison_inputs"] for r in rows
            ),
            "charged_native_invocations": sum(
                r["charged_native_invocations"] for r in rows
            ),
            "search_ms": sum(r["search_ms"] for r in rows),
            "counterfactual_cached_method_ms": sum(
                r["counterfactual_cached_method_ms"] for r in rows
            ),
        }
    return families, by_policy


def primary(summary, oracle_errors):
    rng = np.random.default_rng(SEED)
    indices = rng.integers(0, 12, size=(1000, 12))
    required = ("cvc5", *STRONG)
    unresolved = bool(oracle_errors) or any(summary[m]["unresolved"] for m in required)
    differences = []
    if not unresolved:
        arrays = {m: np.array(summary[m]["stress_family_rates"]) for m in required}
        for draw in indices:
            differences.append(
                float(
                    arrays["cvc5"][draw].mean()
                    - max(arrays[m][draw].mean() for m in STRONG)
                )
            )
        gain = summary["cvc5"]["stress_family_mean"] - max(
            summary[m]["stress_family_mean"] for m in STRONG
        )
        interval = [float(x) for x in np.quantile(differences, [0.025, 0.975])]
        passed = (
            gain >= 0.10
            and interval[0] > 0
            and summary["cvc5"]["false_rejections"] == 0
        )
    else:
        gain, interval, passed = None, None, False
    return {
        "inconclusive": unresolved,
        "gain": gain,
        "interval95": interval,
        "target": 0.10,
        "target_met": passed,
        "bootstrap": {
            "seed": SEED,
            "draws": 1000,
            "indices": indices.tolist(),
            "differences": differences,
        },
    }


def requires_hold(program, point):
    if len(point) != len(program["inputs"]):
        return False
    if any(type(x) is not int for x in point):
        return False
    if any(
        spec["type"] == "nat" and x < 0 for spec, x in zip(program["inputs"], point)
    ):
        return False
    if program["id"] == "cal_sum" and point[0] < 0:
        return False
    if program["id"] == "quotient" and point[1] == 0:
        return False
    return True


def compare_plan(plan, requests, receipts, module_hash, process_exit):
    valid, different, cached_ns = True, False, 0
    for comparison in plan["comparisons"]:
        pair = []
        for key in ("reference", "candidate"):
            req = requests[comparison[key]]
            receipt = receipts.get(req["id"])
            ok = validate_receipt(req, receipt, module_hash, process_exit)
            valid &= ok
            if ok:
                pair.append(receipt["outputs"])
                cached_ns += receipt["elapsed_ns"]
        if len(pair) == 2 and pair[0] != pair[1]:
            different = True
    return {
        "case": plan["case"],
        "policy": plan["policy"],
        "caught": different if valid else None,
        "charged_comparison_inputs": len(plan["comparisons"]),
        "charged_native_invocations": 2 * len(plan["comparisons"]),
        "search_ms": plan["elapsed_ms"],
        "counterfactual_cached_method_ms": cached_ns / 1e6,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dafny", type=Path, required=True)
    args = parser.parse_args()
    frozen = verify_freeze(ROOT, args.dafny.resolve())
    reserve_run(ROOT, frozen["frozen_commit"])
    programs = json.loads((ROOT / "benchmarks/corpus.json").read_text())["programs"]
    case_list = [c for p in programs for c in make_cases(p)]
    assert len(case_list) == 136 and sum(c["stress"] for c in case_list) == 68
    lookup = {p["id"]: p for p in programs}
    domains = {p["id"]: legal_domain(p) for p in programs}
    plans, requests = [], {}
    source_digests = {
        c["id"]: digest(
            {"reference": lookup[c["program"]]["source_sha256"], "guard": c["guard"]}
        )
        for c in case_list
    }

    def add(program, case, point):
        assert requires_hold(program, point), (program["id"], point)
        method = (
            "Ref_" + program["id"]
            if case is None
            else "Case_" + case["id"].replace("--", "_")
        )
        source_hash = (
            program["source_sha256"] if case is None else source_digests[case["id"]]
        )
        req = request(
            method, point, [x["type"] for x in program["outputs"]], source_hash
        )
        requests[req["id"]] = req
        return req["id"]

    started = time.perf_counter_ns()
    for case in case_list:
        p = lookup[case["program"]]
        source = (ROOT / p["source"]).read_text()
        assert hashlib.sha256(source.encode()).hexdigest() == p["source_sha256"]
        view = visible_view(p, case, source)
        variants = [(policy, SEED) for policy in POLICIES] + [
            ("random", seed) for seed in (20261129, 20261130)
        ]
        for policy, seed in variants:
            found = search(policy, view, domains[p["id"]], seed)
            label = policy if seed == SEED else f"random-{seed}"
            found.update(
                {"case": case["id"], "policy": label, "view_sha256": digest(view)}
            )
            points = p["initial"] + found["points"]
            found["comparisons"] = [
                {
                    "args": point,
                    "reference": add(p, None, point),
                    "candidate": add(p, case, point),
                }
                for point in points
            ]
            plans.append(found)
    search_total = (time.perf_counter_ns() - started) / 1e6
    oracle_checks = []
    for case in case_list:
        if case["non_equivalent"]:
            p = lookup[case["program"]]
            point = witness(p, case)
            assert all(
                lo <= x <= hi for x, (lo, hi) in zip(point, p["domain"])
            ) or case["kind"] in {"always", "first"}
            oracle_checks.append(
                {
                    "case": case["id"],
                    "args": point,
                    "reference": add(p, None, point),
                    "candidate": add(p, case, point),
                }
            )
    # Requests added solely for truth validation are not charged to search policies.
    policy_ids = {
        row[key]
        for plan in plans
        for row in plan["comparisons"]
        for key in ("reference", "candidate")
    }
    write("plans.json", {"plans": plans})
    write("cases.json", {"cases": case_list})
    write(
        "requests.json",
        {
            "requests": list(requests.values()),
            "policy_unique_ids": sorted(policy_ids),
            "oracle_checks": oracle_checks,
        },
    )
    compilation = compile_module(ROOT, args.dafny.resolve(), programs, case_list)
    if compilation["success"]:
        rows, execution = execute_requests(ROOT, compilation, list(requests.values()))
    else:
        rows, execution = [], {
            "process_exit": None,
            "process_status": "compilation-unresolved",
            "elapsed_ms": 0,
            "unique_native_invocations": 0,
            "native_method_ms": 0,
            "receipt_errors": [
                "Native compilation failed or timed out; every affected outcome remains unresolved."
            ],
        }
    write(
        "compilation.json", {k: v for k, v in compilation.items() if k != "module_dir"}
    )
    write(
        "native-receipts.json",
        {
            "module_sha256": compilation["module_sha256"],
            "source_sha256": compilation["source_sha256"],
            "process_exit": execution["process_exit"],
            "receipts": rows,
        },
    )
    receipts = {r["id"]: r for r in rows if isinstance(r, dict) and "id" in r}
    oracle_errors = [{"reason": text} for text in execution["receipt_errors"]]
    for req in requests.values():
        receipt = receipts.get(req["id"])
        if not validate_receipt(
            req, receipt, compilation["module_sha256"], execution["process_exit"]
        ):
            oracle_errors.append(
                {"request": req["id"], "reason": "unresolved native receipt"}
            )
            continue
        if req["method"].startswith("Ref_"):
            p = lookup[req["method"][4:]]
            case = None
        else:
            case = next(
                c
                for c in case_list
                if "Case_" + c["id"].replace("--", "_") == req["method"]
            )
            p = lookup[case["program"]]
        expected = oracle_output(p, case, req["args"])
        if receipt["outputs"] != expected or [type(x) for x in receipt["outputs"]] != [
            type(x) for x in expected
        ]:
            oracle_errors.append(
                {"request": req["id"], "reason": "independent scalar/native mismatch"}
            )
    for check in oracle_checks:
        a, b = receipts.get(check["reference"]), receipts.get(check["candidate"])
        if not a or not b or a.get("outputs") == b.get("outputs"):
            oracle_errors.append(
                {
                    "case": check["case"],
                    "reason": "prespecified witness did not confirm difference",
                }
            )
    outcomes = []
    for plan in plans:
        outcomes.append(
            compare_plan(
                plan,
                requests,
                receipts,
                compilation["module_sha256"],
                execution["process_exit"],
            )
        )
    families, summary = summarize(outcomes, case_list)
    result = {
        "scope": {
            "programs": 17,
            "families": 12,
            "cases": 136,
            "stress_non_equivalences": 68,
            "non_equivalences": 102,
            "equivalences": 34,
        },
        "family_order": families,
        "methods": summary,
        "primary": primary(summary, oracle_errors),
        "oracle_errors": oracle_errors,
        "outcomes": outcomes,
        "execution": {
            **execution,
            "policy_unique_native_requests": len(policy_ids),
            "oracle_only_unique_requests": len(requests) - len(policy_ids),
            "oracle_witness_comparisons": len(oracle_checks),
            "search_orchestration_ms": search_total,
            "compilation_ms": compilation["elapsed_ms"],
        },
        "environment": {
            "python": platform.python_version(),
            "cvc5": importlib.metadata.version("cvc5"),
            "numpy": importlib.metadata.version("numpy"),
            "platform": platform.platform(),
        },
    }
    write("study.json", result)
    print(
        json.dumps(
            {
                "scope": result["scope"],
                "primary": {
                    k: v for k, v in result["primary"].items() if k != "bootstrap"
                },
                "oracle_errors": len(oracle_errors),
                "execution": result["execution"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
