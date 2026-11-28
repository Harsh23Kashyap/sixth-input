"""Separate benign fault injection for the released string parser and receipts."""

import ast
import copy
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from native import compile_module, execute_requests, request, validate_receipt
from freeze import verify as verify_freeze

FIXTURES = {
    "success": 'method Main() { print "42\\n"; }',
    "compile_error": "method Main( { broken }",
    "runtime_error": "method Main() { var zero := 0; print 1 / zero; }",
    "timeout": "method Main() decreases * { while true decreases * {} }",
}


def invoke(command, parse):
    started = time.perf_counter_ns()
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True
    )
    try:
        stdout, stderr = process.communicate(timeout=12)
        status, parser_input = "completed", str(stdout)
    except subprocess.TimeoutExpired as error:
        os.killpg(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate()
        status, parser_input = "timeout", str(error)
    return {
        "status": status,
        "exit_code": process.returncode,
        "stdout": stdout.decode(errors="replace"),
        "stderr": stderr.decode(errors="replace"),
        "parser_input": parser_input,
        "legacy_parsed": parse(parser_input),
        "elapsed_ms": (time.perf_counter_ns() - started) / 1e6,
    }


def main():
    if (ROOT / "results/receipt-diagnostic.json").exists():
        raise FileExistsError(
            "Prior diagnostic evidence is immutable; refusing overwrite."
        )
    dafny = Path(sys.argv[1]).resolve()
    verify_freeze(ROOT, dafny)
    folder = ROOT / "analysis/local/receipt-diagnostic"
    folder.mkdir(parents=True, exist_ok=True)
    original = ROOT / "sources/local/clover/equiv_tests.py"
    assert (
        hashlib.sha256(original.read_bytes()).hexdigest()
        == "c263f2b2d2a22bda43515289945327d2435800cf6410c1389e5085115397b9bc"
    ), "The exact pinned MIT parser source is required."
    tree = ast.parse(original.read_text())
    parser = next(
        x
        for x in tree.body
        if isinstance(x, ast.FunctionDef) and x.name == "extract_exe_result"
    )
    namespace = {}
    exec(
        compile(
            ast.Module(body=[parser], type_ignores=[]),
            "MIT-clover-extract_exe_result",
            "exec",
        ),
        namespace,
    )
    parse = namespace["extract_exe_result"]
    processes = []
    for name, source in FIXTURES.items():
        file = folder / f"{name}.dfy"
        file.write_text(source + "\n")
        command = [str(dafny), "run", "--target", "py", "--no-verify", str(file)]
        result = invoke(command, parse)
        result.update(
            {
                "fixture": name,
                "source_sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
            }
        )
        processes.append(result)
    comparisons = []
    for row in processes:
        # Independent identical runs are required; do not call one transcript a
        # second process. The first and second invocations are stored separately.
        name = row["fixture"]
        path = folder / f"{name}.dfy"
        second = invoke(
            [str(dafny), "run", "--target", "py", "--no-verify", str(path)], parse
        )
        first_valid = row["status"] == "completed" and row["exit_code"] == 0
        second_valid = second["status"] == "completed" and second["exit_code"] == 0
        comparisons.append(
            {
                "fixture": name,
                "first": row,
                "second": second,
                "legacy_equal": row["legacy_parsed"] == second["legacy_parsed"],
                "exit_guard_accepts": first_valid
                and second_valid
                and row["stdout"] == second["stdout"],
                "expected_usable": name == "success",
            }
        )
    # Receipt provenance faults start from a real successful compiled authored
    # method, independent of the scored released source collection.
    native_root = folder / "typed"
    (native_root / "src").mkdir(parents=True, exist_ok=True)
    (native_root / "src/worker.py").write_bytes((ROOT / "src/worker.py").read_bytes())
    (native_root / "ref.dfy").write_text(
        "method Authored(x:int) returns(y:int) { y := x+1; }\n"
    )
    program = {
        "id": "receipt",
        "method": "Authored",
        "inputs": [{"name": "x", "type": "int"}],
        "outputs": [{"name": "y", "type": "int"}],
        "requires": [],
        "source": "ref.dfy",
    }
    compiled = compile_module(native_root, dafny, [program], [])
    req = request("Ref_receipt", [41], ["int"], "authored-receipt-fixture")
    rows, facts = execute_requests(native_root, compiled, [req])
    assert facts["receipt_errors"] == [] and rows[0]["outputs"] == [42]
    good = rows[0]
    changes = {
        "valid": {},
        "stale_id": {"id": "stale"},
        "wrong_arguments": {"args": [40]},
        "wrong_module": {"module_sha256": "0" * 64},
        "truncated": {"outputs": []},
        "wrong_type": {"outputs": [True]},
    }
    receipts = []
    for name, replacements in changes.items():
        row = {**copy.deepcopy(good), **replacements}
        receipts.append(
            {
                "fixture": name,
                "receipt": row,
                "typed_guard_accepts": validate_receipt(
                    req, row, compiled["module_sha256"], 0
                ),
                "expected_usable": name == "valid",
            }
        )
    result = {
        "source_parser_sha256": hashlib.sha256(
            ast.get_source_segment(original.read_text(), parser).encode()
        ).hexdigest(),
        "parser_origin": "Pinned MIT Clover extract_exe_result, isolated unchanged; no model pipeline imported.",
        "compiler_wrapper_boundary": "Modern Dafny4.11 Python target; source helper's stdout-bytes string and exception-string parser inputs are retained; timeout is12s instead of20s; not historical full-pipeline replay.",
        "process_pairs": comparisons,
        "typed_request": req,
        "typed_module_sha256": compiled["module_sha256"],
        "typed_faults": receipts,
    }
    (folder / "raw-results.json").write_text(json.dumps(result, indent=2) + "\n")
    # Local compiler diagnostics include absolute source paths. Keep the raw
    # transcript private and publish a consistent tokenized copy for recounting.
    public_text = json.dumps(result, indent=2).replace(str(ROOT), "$PROJECT")
    (ROOT / "results/receipt-diagnostic.json").write_text(public_text + "\n")
    print(
        json.dumps(
            {
                "process_pairs": len(comparisons),
                "legacy_fault_acceptances": sum(
                    x["legacy_equal"] and not x["expected_usable"] for x in comparisons
                ),
                "exit_guard_fault_acceptances": sum(
                    x["exit_guard_accepts"] and not x["expected_usable"]
                    for x in comparisons
                ),
                "typed_checks": len(receipts),
                "typed_fault_acceptances": sum(
                    x["typed_guard_accepts"] and not x["expected_usable"]
                    for x in receipts
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
