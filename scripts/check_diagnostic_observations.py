"""Additive, post-exposure recount; the original strict diagnostic stays failed."""

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def legacy(text):
    marker = "Dafny program verifier did not attempt verification"
    before, found, after = text.partition(marker)
    return after.strip()[:-1] if found else "Uncompiled"


def main():
    for item in json.loads(
        (ROOT / "results/original-evidence-hashes.json").read_text()
    )["files"]:
        assert (
            hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest()
            == item["sha256"]
        )
    value = json.loads((ROOT / "results/receipt-diagnostic.json").read_text())
    pairs = {r["fixture"]: r for r in value["process_pairs"]}
    assert len(pairs) == len(value["process_pairs"]) == 4
    assert set(pairs) == {"success", "compile_error", "runtime_error", "timeout"}
    for row in pairs.values():
        a, b = row["first"], row["second"]
        for run in (a, b):
            assert (
                type(run["elapsed_ms"]) in (int, float)
                and math.isfinite(run["elapsed_ms"])
                and run["elapsed_ms"] >= 0
            )
            assert legacy(run["parser_input"]) == run["legacy_parsed"]
        assert row["legacy_equal"] == (
            legacy(a["parser_input"]) == legacy(b["parser_input"])
        )
        assert row["exit_guard_accepts"] == (
            a["status"] == b["status"] == "completed"
            and a["exit_code"] == b["exit_code"] == 0
            and a["stdout"] == b["stdout"]
        )
    positive = pairs["success"]
    assert (
        positive["first"]["status"] == "timeout" and positive["first"]["exit_code"] < 0
    )
    assert (
        positive["second"]["status"] == "completed"
        and positive["second"]["exit_code"] == 0
        and "42" in positive["second"]["stdout"]
    )
    faults = [pairs[name] for name in ("compile_error", "runtime_error", "timeout")]
    assert all(r["legacy_equal"] and not r["exit_guard_accepts"] for r in faults)
    assert all(
        pairs[name][k]["exit_code"] != 0
        for name in ("compile_error", "runtime_error")
        for k in ("first", "second")
    )
    assert all(pairs["timeout"][k]["status"] == "timeout" for k in ("first", "second"))
    req = value["typed_request"]
    assert req["args"] == [41] and req["types"] == ["int"]
    body = json.dumps(
        {k: v for k, v in req.items() if k != "id"},
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    assert hashlib.sha256(body).hexdigest() == req["id"]
    typed = value["typed_faults"]
    assert len(typed) == 6 and {r["fixture"] for r in typed} == {
        "valid",
        "stale_id",
        "wrong_arguments",
        "wrong_module",
        "truncated",
        "wrong_type",
    }
    for row in typed:
        receipt = row["receipt"]
        usable = all(
            receipt.get(k) == req[k] for k in ("id", "method", "args", "source_digest")
        )
        usable &= type(receipt.get("args")) is list and all(
            type(x) is int for x in receipt["args"]
        )
        usable &= receipt.get("compiled_method") == req["method"].replace("_", "__")
        usable &= (
            receipt.get("module_sha256") == value["typed_module_sha256"]
            and receipt.get("status") == "success"
        )
        usable &= (
            type(receipt.get("outputs")) is list
            and len(receipt["outputs"]) == 1
            and type(receipt["outputs"][0]) is int
        )
        usable &= type(receipt.get("elapsed_ns")) is int and receipt["elapsed_ns"] >= 0
        assert (
            usable
            == row["typed_guard_accepts"]
            == row["expected_usable"]
            == (row["fixture"] == "valid")
        )
    report = {
        "experiment_status": "partial/unresolved",
        "classification": "post-exposure descriptive recount",
        "original_strict_checker": "failed: first CLI positive control timed out",
        "cli_positive_runs_usable": 1,
        "cli_positive_runs_total": 2,
        "intended_failure_pairs": 3,
        "legacy_equal_failure_pairs": 3,
        "exit_guard_accepted_failure_pairs": 0,
        "typed_valid_receipts": 1,
        "typed_corrupted_receipts": 5,
        "typed_accepted_corruptions": 0,
        "recount": "recorded observations consistent",
        "new_native_runs": 0,
        "full_clover_pipeline": False,
    }
    (ROOT / "results/diagnostic-observations.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
