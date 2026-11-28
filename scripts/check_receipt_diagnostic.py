"""Independent recount of the isolated parser and typed receipt fault fixtures."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse(text):
    phrase = "Dafny program verifier did not attempt verification"
    index = text.find(phrase)
    return text[index + len(phrase) :].strip()[:-1] if index >= 0 else "Uncompiled"


def main():
    value = json.loads((ROOT / "results/receipt-diagnostic.json").read_text())
    assert len(value["process_pairs"]) == 4
    assert {x["fixture"] for x in value["process_pairs"]} == {
        "success",
        "compile_error",
        "runtime_error",
        "timeout",
    }
    for row in value["process_pairs"]:
        a, b = row["first"], row["second"]
        assert parse(a["parser_input"]) == a["legacy_parsed"]
        assert parse(b["parser_input"]) == b["legacy_parsed"]
        assert row["legacy_equal"] == (a["legacy_parsed"] == b["legacy_parsed"])
        assert row["exit_guard_accepts"] == (
            a["status"] == b["status"] == "completed"
            and a["exit_code"] == b["exit_code"] == 0
            and a["stdout"] == b["stdout"]
        )
        assert row["expected_usable"] == (row["fixture"] == "success")
        if row["fixture"] == "success":
            assert a["exit_code"] == b["exit_code"] == 0 and "42" in a["stdout"]
        elif row["fixture"] == "timeout":
            assert (
                a["status"] == b["status"] == "timeout"
                and a["exit_code"] < 0
                and b["exit_code"] < 0
            )
        else:
            assert (
                a["status"] == b["status"] == "completed"
                and a["exit_code"] != 0
                and b["exit_code"] != 0
            )
    req = value["typed_request"]
    assert req["args"] == [41] and req["types"] == ["int"]
    assert (
        hashlib.sha256(
            json.dumps(
                {k: v for k, v in req.items() if k != "id"},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        == req["id"]
    )
    assert len(value["typed_faults"]) == 6
    assert {r["fixture"] for r in value["typed_faults"]} == {
        "valid",
        "stale_id",
        "wrong_arguments",
        "wrong_module",
        "truncated",
        "wrong_type",
    }
    for row in value["typed_faults"]:
        receipt = row["receipt"]
        accepts = all(
            receipt.get(k) == req[k] for k in ("id", "method", "args", "source_digest")
        )
        accepts &= all(type(x) is int for x in receipt["args"])
        accepts &= receipt.get("compiled_method") == req["method"].replace("_", "__")
        accepts &= (
            receipt.get("module_sha256") == value["typed_module_sha256"]
            and receipt.get("status") == "success"
        )
        accepts &= (
            len(receipt.get("outputs", [])) == 1 and type(receipt["outputs"][0]) is int
        )
        assert row["typed_guard_accepts"] == accepts
        assert accepts == row["expected_usable"] == (row["fixture"] == "valid")
    print(
        json.dumps(
            {
                "process_pairs_recounted": 4,
                "typed_faults_recounted": 6,
                "result": "pass",
            }
        )
    )


if __name__ == "__main__":
    main()
