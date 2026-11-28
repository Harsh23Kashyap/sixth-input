"""Compile audited sources and bind typed execution receipts to requests."""

import hashlib
import json
import re
import subprocess
import sys
import time

from guards import digest, render


def generated_source(root, programs, cases):
    chunks = []
    for program in programs:
        source = (root / program["source"]).read_text()
        source = re.sub(
            rf"\bmethod\s+{program['method']}\b",
            f"method Ref_{program['id']}",
            source,
            count=1,
        )
        chunks.append(source)
    lookup = {p["id"]: p for p in programs}
    for case in cases:
        p = lookup[case["program"]]
        args = ", ".join(f"{v['name']}: {v['type']}" for v in p["inputs"])
        names = [v["name"] for v in p["inputs"]]
        outs = [f"out_{i}" for i in range(len(p["outputs"]))]
        signature = ", ".join(
            f"{v}: {spec['type']}" for v, spec in zip(outs, p["outputs"])
        )
        changed = (
            f"!{outs[0]}" if p["outputs"][0]["type"] == "bool" else f"{outs[0]} + 1"
        )
        requirement = "\n".join(f"  requires {r}" for r in p["requires"])
        body = f"""method Case_{case['id'].replace('--', '_')}({args}) returns ({signature})
{requirement}
{{
  {', '.join(outs)} := Ref_{p['id']}({', '.join(names)});
  if {render(case['guard'], names)} {{ {outs[0]} := {changed}; }}
}}
"""
        chunks.append(body)
    return "\n\n".join(chunks)


def compile_module(root, dafny, programs, cases):
    build = root / "analysis/local/native"
    build.mkdir(parents=True, exist_ok=True)
    source = generated_source(root, programs, cases)
    input_path = build / "study.dfy"
    input_path.write_text(source)
    started = time.perf_counter_ns()
    command = [
        str(dafny),
        "translate",
        "py",
        "--no-verify",
        "--include-runtime",
        "--output",
        str(build / "study"),
        str(input_path),
    ]
    try:
        process = subprocess.run(command, capture_output=True, text=True, timeout=120)
        stdout, stderr, exit_code, status = (
            process.stdout,
            process.stderr,
            process.returncode,
            "completed",
        )
    except subprocess.TimeoutExpired as error:
        decode = lambda text: (
            text.decode(errors="replace") if isinstance(text, bytes) else text or ""
        )
        stdout, stderr, exit_code, status = (
            decode(error.stdout),
            decode(error.stderr),
            None,
            "timeout",
        )
    (build / "compiler.stdout").write_text(stdout)
    (build / "compiler.stderr").write_text(stderr)
    elapsed = (time.perf_counter_ns() - started) / 1e6
    module = build / "study-py/module_.py"
    succeeded = exit_code == 0 and module.is_file()
    return {
        "module_dir": module.parent if succeeded else None,
        "module_sha256": (
            hashlib.sha256(module.read_bytes()).hexdigest() if succeeded else None
        ),
        "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "elapsed_ms": elapsed,
        "exit_code": exit_code,
        "status": status,
        "success": succeeded,
        "stdout_sha256": hashlib.sha256(stdout.encode()).hexdigest(),
        "stderr_sha256": hashlib.sha256(stderr.encode()).hexdigest(),
    }


def request(method, args, types, source_digest):
    value = {
        "method": method,
        "args": list(args),
        "types": types,
        "source_digest": source_digest,
    }
    value["id"] = digest(value)
    return value


def validate_receipt(expected, receipt, module_hash, process_exit):
    if process_exit != 0 or not isinstance(receipt, dict):
        return False
    if (
        receipt.get("id") != expected["id"]
        or receipt.get("method") != expected["method"]
    ):
        return False
    if receipt.get("compiled_method") != expected["method"].replace("_", "__"):
        return False
    actual_args = receipt.get("args")
    if not isinstance(actual_args, list) or any(
        type(x) is not int for x in actual_args
    ):
        return False
    if (
        actual_args != expected["args"]
        or receipt.get("source_digest") != expected["source_digest"]
    ):
        return False
    if (
        receipt.get("module_sha256") != module_hash
        or receipt.get("status") != "success"
    ):
        return False
    if type(receipt.get("elapsed_ns")) is not int or receipt["elapsed_ns"] < 0:
        return False
    values = receipt.get("outputs")
    if not isinstance(values, list) or len(values) != len(expected["types"]):
        return False
    for value, kind in zip(values, expected["types"]):
        if type(value) is not (bool if kind == "bool" else int):
            return False
        if kind == "nat" and value < 0:
            return False
    return True


def execute_requests(root, compilation, requests):
    command = [
        sys.executable,
        str(root / "src/worker.py"),
        str(compilation["module_dir"]),
    ]
    started = time.perf_counter_ns()
    errors = []
    try:
        process = subprocess.run(
            command,
            input=json.dumps(
                {"module_sha256": compilation["module_sha256"], "requests": requests}
            ),
            capture_output=True,
            text=True,
            timeout=120,
        )
        stdout, stderr, process_exit, process_status = (
            process.stdout,
            process.stderr,
            process.returncode,
            "completed",
        )
    except subprocess.TimeoutExpired as error:
        decode = lambda value: (
            value.decode(errors="replace") if isinstance(value, bytes) else value or ""
        )
        stdout, stderr, process_exit, process_status = (
            decode(error.stdout),
            decode(error.stderr),
            None,
            "timeout",
        )
        errors.append("Native worker timed out")
    elapsed = (time.perf_counter_ns() - started) / 1e6
    (root / "analysis/local/native/worker.stderr").write_text(stderr)
    (root / "analysis/local/native/worker.stdout").write_text(stdout)
    if process_exit != 0:
        errors.append("Native worker process did not exit successfully")
    try:
        parsed = json.loads(stdout)
    except (ValueError, TypeError):
        parsed = {"receipts": []}
        errors.append("Malformed worker JSON")
    rows = parsed.get("receipts", []) if isinstance(parsed, dict) else []
    if not isinstance(rows, list):
        rows = []
        errors.append("Receipt collection is not a list")
    if len(rows) != len(requests):
        errors.append("Missing or extra native receipts")
    for i, expected in enumerate(requests):
        receipt = rows[i] if i < len(rows) else None
        if not validate_receipt(
            expected, receipt, compilation["module_sha256"], process_exit
        ):
            errors.append(f"Unresolved or out-of-order receipt {expected['id']}")
    return rows, {
        "process_exit": process_exit,
        "process_status": process_status,
        "elapsed_ms": elapsed,
        "unique_native_invocations": len(rows),
        "native_method_ms": sum(
            r.get("elapsed_ns", 0)
            for r in rows
            if isinstance(r, dict)
            and type(r.get("elapsed_ns")) is int
            and r["elapsed_ns"] >= 0
        )
        / 1e6,
        "receipt_errors": errors,
        "stdout_sha256": hashlib.sha256(stdout.encode()).hexdigest(),
        "stderr_sha256": hashlib.sha256(stderr.encode()).hexdigest(),
        "stdout_bytes": len(stdout.encode()),
        "stderr_bytes": len(stderr.encode()),
    }
