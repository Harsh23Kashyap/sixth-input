"""Build the prospectively specified scalar corpus without executing it."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "sources/local/dataset/CloverBench"
NAMES = (
    "abs avg cal_sum double_quadruple integer_square_root is_even min_of_two "
    "multi_return quotient return_seven swap swap_arith swap_sim triple triple2 triple3 triple4"
).split()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    programs = []
    for name in NAMES:
        source_path = UPSTREAM / f"textbook_algo/{name}/{name}_strong.dfy"
        tests_path = UPSTREAM / f"textbook_algo_unit_tests/{name}/{name}_tests.dfy"
        source, tests = source_path.read_text(), tests_path.read_text()
        signature = re.search(
            r"method\s+(\w+)\s*\(([^)]*)\)\s*returns\s*\(([^)]*)\)", source
        )
        assert signature, name
        method, in_text, out_text = signature.groups()
        variables = lambda text: [
            dict(zip(("name", "type"), map(str.strip, item.split(":"))))
            for item in text.split(",")
        ]
        inputs, outputs = variables(in_text), variables(out_text)
        calls = re.findall(rf":=\s*{method}\s*\(([-\d,\s]+)\)", tests)
        initial = [[int(x.strip()) for x in call.split(",")] for call in calls]
        assert len(initial) == 5 and len({tuple(x) for x in initial}) == 5, (
            name,
            initial,
        )
        assert all(len(x) == len(inputs) for x in initial)
        assert all(x["type"] in {"int", "nat"} for x in inputs)
        assert all(x["type"] in {"int", "nat", "bool"} for x in outputs)
        family = (
            "triple"
            if name.startswith("triple")
            else "swap" if name.startswith("swap") else name
        )
        dest = ROOT / f"benchmarks/reference/{name}.dfy"
        dest.write_text(source)
        programs.append(
            {
                "id": name,
                "family": family,
                "method": method,
                "inputs": inputs,
                "outputs": outputs,
                "initial": initial,
                "source": str(dest.relative_to(ROOT)),
                "source_sha256": sha(source.encode()),
                "upstream_source": str(source_path.relative_to(ROOT / "sources/local")),
                "tests_sha256": sha(tests.encode()),
                "requires": re.findall(r"^\s*requires\s+(.+)$", source, re.MULTILINE),
                "domain": [
                    [
                        (
                            1
                            if name == "quotient" and i == 1
                            else 0 if arg["type"] == "nat" or name == "cal_sum" else -64
                        ),
                        64,
                    ]
                    for i, arg in enumerate(inputs)
                ],
            }
        )
    assert len(programs) == 17 and len({p["family"] for p in programs}) == 12
    (ROOT / "benchmarks/corpus.json").write_text(
        json.dumps({"programs": programs}, indent=2) + "\n"
    )
    ledger = []
    for path in sorted((UPSTREAM / "textbook_algo").glob("*/*_strong.dfy")):
        name = path.parent.name
        if name in NAMES:
            reason = "Included: audited scalar input/output method; selected source and five-input driver read through EOF."
        elif name == "cal_ans":
            reason = "Excluded: zero inputs leave no extra-input selection problem."
        elif name == "swap_bitvector":
            reason = "Excluded: bitvector arithmetic outside the declared integer/natural subset."
        elif name == "compare":
            reason = "Excluded: generic type input outside the declared concrete scalar subset."
        else:
            reason = "Excluded by signature: heap, collection, string, generic or higher-order argument/output. Body not claimed fully read."
        ledger.append(
            {
                "program": name,
                "included": name in NAMES,
                "source_sha256": sha(path.read_bytes()),
                "reason": reason,
            }
        )
    assert len(ledger) == 62
    (ROOT / "sources/subset-coverage.json").write_text(
        json.dumps({"strong_files": ledger}, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                "programs": len(programs),
                "families": 12,
                "coverage_rows": len(ledger),
                "execution": False,
            }
        )
    )


if __name__ == "__main__":
    main()
