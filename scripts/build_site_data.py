"""Export saved evidence for the static application; no policy/native reruns."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from guards import render
from native import generated_source


def read(name):
    return json.loads((ROOT / name).read_text())


def write(path, value):
    path.write_text(json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n")


def method_text(source, name):
    start = source.index("method " + name + "(")
    opening = source.index("{", start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end]


def main():
    output = ROOT / "website/data"
    output.mkdir(parents=True, exist_ok=True)
    study = read("results/study.json")
    assert study["oracle_errors"] == [] and not study["primary"]["inconclusive"]
    assert read("results/validation.json")["result"] == "pass"
    corpus = read("benchmarks/corpus.json")["programs"]
    programs = {p["id"]: p for p in corpus}
    cases = read("results/cases.json")["cases"]
    evidence = read("results/native-receipts.json")
    receipts = {r["id"]: r for r in evidence["receipts"]}
    plans = read("results/plans.json")["plans"]
    by_case = {}
    for plan in plans:
        by_case.setdefault(plan["case"], []).append(plan)
    outcomes = {(r["case"], r["policy"]): r for r in study["outcomes"]}
    compiled_source = generated_source(ROOT, corpus, cases)
    assert (
        hashlib.sha256(compiled_source.encode()).hexdigest()
        == evidence["source_sha256"]
    )

    def comparison(pair):
        ref, candidate = receipts[pair["reference"]], receipts[pair["candidate"]]
        return {
            "args": pair["args"],
            "reference": ref["outputs"],
            "candidate": candidate["outputs"],
            "different": ref["outputs"] != candidate["outputs"],
            "reference_id": ref["id"],
            "candidate_id": candidate["id"],
            "reference_ns": ref["elapsed_ns"],
            "candidate_ns": candidate["elapsed_ns"],
        }

    exported_cases = []
    for case in cases:
        p = programs[case["program"]]
        source_plans = by_case[case["id"]]
        original = next(x for x in source_plans if x["policy"] == "original")
        methods = {}
        for plan in source_plans:
            assert plan["comparisons"][:5] == original["comparisons"]
            row = outcomes[(case["id"], plan["policy"])]
            methods[plan["policy"]] = {
                "caught": row["caught"],
                "extra": [comparison(x) for x in plan["comparisons"][5:]],
                "search_ms": plan["elapsed_ms"],
                "evaluated_points": len(plan["evaluated"]),
                "solver_calls": plan["solver_calls"],
                "solver_statuses": plan["solver_statuses"],
                "deadline_overrun": plan["deadline_overrun"],
                "fallback": plan.get("fallback", False),
                "seed": plan["seed"],
                "logical_native_calls": row["charged_native_invocations"],
            }
        exported_cases.append(
            {
                **{
                    k: case[k]
                    for k in (
                        "id",
                        "program",
                        "family",
                        "kind",
                        "stress",
                        "non_equivalent",
                    )
                },
                "guard": case["guard"],
                "guard_source": render(case["guard"], [x["name"] for x in p["inputs"]]),
                "wrapper_source": method_text(
                    compiled_source, "Case_" + case["id"].replace("--", "_")
                ),
                "original": [comparison(x) for x in original["comparisons"]],
                "methods": methods,
            }
        )
    public_programs = {
        p["id"]: {
            **{
                k: p[k]
                for k in (
                    "id",
                    "family",
                    "method",
                    "inputs",
                    "outputs",
                    "domain",
                    "requires",
                    "source_sha256",
                )
            },
            "source": (ROOT / p["source"]).read_text(),
        }
        for p in corpus
    }
    write(
        output / "cases.json",
        {
            "programs": public_programs,
            "cases": exported_cases,
            "module_sha256": evidence["module_sha256"],
            "compiled_source_sha256": evidence["source_sha256"],
        },
    )
    primary = {k: v for k, v in study["primary"].items() if k != "bootstrap"}
    write(
        output / "overview.json",
        {
            "scope": study["scope"],
            "methods": study["methods"],
            "family_order": study["family_order"],
            "primary": primary,
            "execution": study["execution"],
            "environment": study["environment"],
            "scientific_commit": read("freeze.json")["frozen_commit"],
            "source_repository": "https://github.com/stanford-centaur/Clover/tree/c91cc17ceb7115eca9fdd1db068e7a925010ed64",
            "primary_data_sha256": hashlib.sha256(
                (ROOT / "results/study.json").read_bytes()
            ).hexdigest(),
        },
    )
    observations = read("results/diagnostic-observations.json")
    assert observations["experiment_status"] == "partial/unresolved"
    write(
        output / "diagnostic.json",
        {
            "observations": observations,
            "evidence": read("results/receipt-diagnostic.json"),
        },
    )
    default = next(x for x in exported_cases if x["id"] == "abs--singleton")
    assert all(not row["different"] for row in default["original"])
    assert default["methods"]["cvc5"]["caught"]
    print(
        json.dumps(
            {
                "cases": len(exported_cases),
                "programs": len(public_programs),
                "files": [
                    {
                        "path": str(p.relative_to(ROOT)),
                        "bytes": p.stat().st_size,
                        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                    }
                    for p in sorted(output.glob("*.json"))
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
