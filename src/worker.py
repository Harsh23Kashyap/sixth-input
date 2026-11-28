"""Isolated worker for the audited Dafny-generated module."""

import json
import hashlib
import sys
import time
from pathlib import Path


def main():
    sys.path.insert(0, sys.argv[1])
    import module_

    data = json.load(sys.stdin)
    actual_module_hash = hashlib.sha256(Path(module_.__file__).read_bytes()).hexdigest()
    receipts = []
    for item in data["requests"]:
        result = {k: item[k] for k in ("id", "method", "args", "source_digest")}
        result["module_sha256"] = actual_module_hash
        result["compiled_method"] = item["method"].replace("_", "__")
        started = time.perf_counter_ns()
        try:
            outputs = getattr(module_.default__, result["compiled_method"])(
                *item["args"]
            )
            result["outputs"] = list(outputs) if len(item["types"]) > 1 else [outputs]
            result["status"] = "success"
        except Exception as error:
            result["status"] = "exception"
            result["exception_type"] = type(error).__name__
        result["elapsed_ns"] = time.perf_counter_ns() - started
        receipts.append(result)
    json.dump({"receipts": receipts}, sys.stdout)


if __name__ == "__main__":
    main()
