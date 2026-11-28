import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from guards import evaluate, legal_domain, make_cases, visible_view
from native import compile_module, execute_requests, request, validate_receipt
from search import search
from study import compare_plan, primary, requires_hold
from freeze import record, reserve_run, verify
from validate_results import (
    assert_outcome_keys,
    assert_plan_timing,
    verify_scalar_receipt,
)


def fixture():
    return {
        "domain": [[-4, 4]],
        "initial": [[0], [1], [2], [3], [4]],
        "guard": ["ge", ["v", 0], -4],
        "source": "method Authored(x:int) returns(y:int) {y:=x;}",
        "guard_source": "x >= -4",
    }


class CoreTests(unittest.TestCase):
    def test_extra_inputs_exclude_original_for_all_arms(self):
        view = fixture()
        for method in ("boundary", "exhaustive", "random", "cvc5", "uniform"):
            result = search(method, view, [(i,) for i in range(-4, 5)])
            points = result["points"]
            self.assertLessEqual(len(points), 3)
            self.assertEqual(len(points), len({tuple(p) for p in points}))
            self.assertTrue(all(p[0] < 0 for p in points), (method, result))

    def test_solver_unsat_is_no_proof_of_program_equivalence(self):
        view = fixture()
        view["guard"] = ["eq", ["v", 0], 0]
        result = search("cvc5", view, [(i,) for i in range(-4, 5)])
        self.assertEqual(result["solver_statuses"], ["unsat"])
        self.assertTrue(result["fallback"])
        self.assertEqual(result["points"], [[-4], [-3], [-2]])

    def test_deadline_before_solver_call_remains_visible(self):
        view = fixture()
        with patch(
            "search.time.perf_counter_ns", side_effect=[0, 2_000_000_000, 2_000_000_001]
        ):
            result = search("cvc5", view, [(i,) for i in range(-4, 5)])
        self.assertEqual(result["solver_statuses"], ["deadline-before-call"])
        self.assertTrue(result["deadline_overrun"])
        self.assertTrue(result["fallback"])

    def test_unknown_keeps_fallback_distinct(self):
        class Unknown:
            def isSat(self):
                return False

            def __str__(self):
                return "unknown (TIMEOUT)"

        class Solver:
            def __getattr__(self, name):
                return lambda *args: Unknown() if name == "checkSat" else 0

        with patch("search.cvc5.Solver", Solver):
            result = search("cvc5", fixture(), [(i,) for i in range(-4, 5)])
        self.assertEqual(result["solver_statuses"], ["unknown (TIMEOUT)"])
        self.assertEqual(result["solver_calls"], 1)
        self.assertTrue(result["fallback"])

    def test_literal_neighbors_and_modulo(self):
        view = fixture()
        view.update(
            {
                "domain": [[-20, 20]],
                "guard": ["eq", ["mod", ["v", 0], 17], 11],
                "guard_source": "x % 17 == 11",
            }
        )
        result = search("boundary", view, [(i,) for i in range(-20, 21)])
        self.assertIn([11], result["points"])
        self.assertTrue(evaluate(view["guard"], [-6]))

    def test_label_noninterference(self):
        p = {
            "id": "authored",
            "family": "authored",
            "inputs": [{"name": "x", "type": "int"}],
            "outputs": [{"name": "y", "type": "int"}],
            "initial": [[0], [1], [2], [3], [4]],
            "domain": [[-4, 4]],
        }
        case = {
            "guard": ["eq", ["v", 0], -3],
            "non_equivalent": True,
            "kind": "hidden",
            "stress": True,
            "id": "secret",
        }
        first = visible_view(p, case, "authored")
        case.update(
            {"non_equivalent": False, "kind": "other", "stress": False, "id": "changed"}
        )
        second = visible_view(p, case, "authored")
        self.assertEqual(first, second)
        a, b = search("random", first, legal_domain(p)), search(
            "random", second, legal_domain(p)
        )
        self.assertEqual(a["points"], b["points"])
        self.assertEqual(a["case_seed"], b["case_seed"])

    def test_receipt_provenance_types_and_failures(self):
        req = request("Authored", [1], ["bool"], "source")
        ok = {
            **req,
            "module_sha256": "module",
            "compiled_method": "Authored",
            "status": "success",
            "outputs": [True],
            "elapsed_ns": 0,
        }
        self.assertTrue(validate_receipt(req, ok, "module", 0))
        for field, value in (
            ("id", "stale"),
            ("args", [2]),
            ("args", [True]),
            ("source_digest", "old"),
            ("module_sha256", "old"),
            ("status", "exception"),
            ("outputs", [1]),
            ("outputs", []),
            ("elapsed_ns", -1),
            ("elapsed_ns", float("nan")),
        ):
            row = {**ok, field: value}
            self.assertFalse(validate_receipt(req, row, "module", 0), (field, value))
        self.assertFalse(validate_receipt(req, ok, "module", 1))
        self.assertFalse(validate_receipt(req, None, "module", 0))

    def test_native_authored_fixture(self):
        dafny = ROOT / "tools/local/dafny-4.11.0/dafny/dafny"
        if not dafny.exists():
            self.skipTest(
                "Official compiler is not installed; this native fixture is local-only"
            )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "src").mkdir()
            (root / "src/worker.py").write_bytes((ROOT / "src/worker.py").read_bytes())
            (root / "ref.dfy").write_text(
                "method Authored(x:int) returns(y:int,b:bool) {y:=x+1; b:=x%2==0;}"
            )
            p = {
                "id": "authored",
                "family": "authored",
                "method": "Authored",
                "inputs": [{"name": "x", "type": "int"}],
                "outputs": [
                    {"name": "y", "type": "int"},
                    {"name": "b", "type": "bool"},
                ],
                "source": "ref.dfy",
                "requires": [],
            }
            c = {
                "id": "authored--fixture",
                "program": "authored",
                "guard": ["eq", ["v", 0], 2],
            }
            compilation = compile_module(root, dafny, [p], [c])
            reqs = [
                request("Ref_authored", [2], ["int", "bool"], "reference"),
                request("Case_authored_fixture", [2], ["int", "bool"], "candidate"),
            ]
            rows, timing = execute_requests(root, compilation, reqs)
            self.assertEqual(timing["receipt_errors"], [])
            self.assertEqual(rows[0]["outputs"], [3, True])
            self.assertEqual(rows[1]["outputs"], [4, True])

    def test_static_corpus_grouping_and_requires(self):
        programs = json.loads((ROOT / "benchmarks/corpus.json").read_text())["programs"]
        self.assertEqual(len(programs), 17)
        self.assertEqual(len({p["family"] for p in programs}), 12)
        cases = [c for p in programs for c in make_cases(p)]
        self.assertEqual(len(cases), 136)
        self.assertEqual(sum(c["stress"] for c in cases), 68)
        p = next(p for p in programs if p["id"] == "quotient")
        self.assertFalse(requires_hold(p, [2, 0]))
        self.assertFalse(requires_hold(p, [True, 1]))
        self.assertTrue(requires_hold(p, [2, 1]))

    def test_bootstrap_remax_and_inconclusive(self):
        summary = {
            name: {
                "stress_family_rates": [value] * 12,
                "stress_family_mean": value,
                "unresolved": 0,
                "false_rejections": 0,
            }
            for name, value in (
                ("cvc5", 1.0),
                ("boundary", 0.5),
                ("exhaustive", 0.25),
                ("random", 0.75),
            )
        }
        result = primary(summary, [])
        self.assertTrue(result["target_met"])
        self.assertEqual(result["interval95"], [0.25, 0.25])
        self.assertEqual(len(result["bootstrap"]["differences"]), 1000)
        self.assertTrue(
            primary(summary, [{"reason": "missing receipt"}])["inconclusive"]
        )
        summary["cvc5"]["unresolved"] = 1
        self.assertIsNone(primary(summary, [])["gain"])

    def test_independent_semantic_checker_rejects_corruption(self):
        p = {"family": "triple", "initial": [[0]]}
        verify_scalar_receipt(p, None, {"args": [2], "outputs": [6]})
        with self.assertRaises(AssertionError):
            verify_scalar_receipt(p, None, {"args": [2], "outputs": [999]})

    def test_independent_outcome_key_and_timing_corruption(self):
        expected = {("a", "cvc5"), ("b", "cvc5")}
        good = [{"case": case, "policy": policy} for case, policy in sorted(expected)]
        assert_outcome_keys(good, expected)
        with self.assertRaises(AssertionError):
            assert_outcome_keys([good[0], good[0]], expected)
        for bad in (-1, float("nan"), float("inf"), True):
            with self.assertRaises(AssertionError):
                assert_plan_timing({"elapsed_ms": bad, "deadline_overrun": False})

    def test_missing_failed_and_malformed_worker_stay_unresolved(self):
        req = request("Authored", [1], ["int"], "source")
        plan = {
            "case": "fixture",
            "policy": "cvc5",
            "comparisons": [{"reference": req["id"], "candidate": req["id"]}],
            "elapsed_ms": 0,
        }
        row = compare_plan(plan, {req["id"]: req}, {}, "module", 0)
        self.assertIsNone(row["caught"])
        summary = {
            name: {
                "stress_family_rates": [None] * 12,
                "stress_family_mean": None,
                "unresolved": 1,
                "false_rejections": 0,
            }
            for name in ("cvc5", "boundary", "exhaustive", "random")
        }
        self.assertTrue(primary(summary, [])["inconclusive"])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "analysis/local/native").mkdir(parents=True)
            compilation = {"module_dir": root, "module_sha256": "module"}
            timeout = subprocess.TimeoutExpired(
                "authored", 120, output=b"partial stdout", stderr=b"timeout stderr"
            )
            variants = [
                timeout,
                subprocess.CompletedProcess([], 1, '{"receipts":[]}', "failed stderr"),
                subprocess.CompletedProcess([], 0, "malformed", "parse stderr"),
            ]
            for fixture in variants:
                with patch(
                    "native.subprocess.run",
                    side_effect=fixture if isinstance(fixture, Exception) else None,
                    return_value=fixture,
                ):
                    rows, facts = execute_requests(root, compilation, [req])
                self.assertTrue(facts["receipt_errors"])
                self.assertEqual(rows, [])
                self.assertTrue(
                    (root / "analysis/local/native/worker.stderr").read_text()
                )

    def test_existing_result_guard_preserves_prior_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            reserve_run(root, "frozen")
            prior = (root / "results/run-lock.json").read_bytes()
            with self.assertRaises(FileExistsError):
                reserve_run(root, "second")
            self.assertEqual((root / "results/run-lock.json").read_bytes(), prior)

    def test_freeze_checks_committed_bytes_and_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "src").mkdir()
            (root / "sources").mkdir()
            names = [
                "FREEZE_INPUTS.txt",
                "src/freeze.py",
                "src/study.py",
                "src/validate_results.py",
                "sources/environment.json",
            ]
            (root / "FREEZE_INPUTS.txt").write_text("\n".join(names) + "\n")
            for name in names[1:4]:
                (root / name).write_text("# Independently authored freeze fixture\n")
            (root / "sources/environment.json").write_bytes(
                (ROOT / "sources/environment.json").read_bytes()
            )
            executable = root / "fixture-tool"
            executable.write_bytes(b"authored fixture executable bytes")

            def git(*args):
                return subprocess.run(
                    ["git", *args], cwd=root, capture_output=True, check=True
                )

            git("init", "--initial-branch=main")
            git("config", "user.name", "Harsh Kashyap")
            git(
                "config",
                "user.email",
                "55448981+Harsh23Kashyap@users.noreply.github.com",
            )
            git("add", *names)
            git("commit", "-m", "Record authored freeze fixture")
            record(root, executable)
            verify(root, executable)
            (root / "src/study.py").write_text("changed after freeze")
            with self.assertRaises(AssertionError):
                verify(root, executable)


if __name__ == "__main__":
    unittest.main()
