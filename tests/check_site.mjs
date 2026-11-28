import assert from "node:assert/strict";
import fs from "node:fs";
import crypto from "node:crypto";
import {
  evaluateGuard,
  outcomeName,
  PRIMARY_METHODS,
} from "../website/model.mjs";

const read = (name) =>
  JSON.parse(fs.readFileSync(new URL("../" + name, import.meta.url), "utf8"));
const saved = read("website/data/cases.json");
const native = read("results/native-receipts.json");
const receipts = new Map(native.receipts.map((r) => [r.id, r]));
const raw = read("results/study.json");
const actualOutcomes = new Map(
  raw.outcomes.map((r) => [r.case + "|" + r.policy, r.caught]),
);
assert.equal(saved.cases.length, 136);
assert.equal(Object.keys(saved.programs).length, 17);
assert.equal(new Set(saved.cases.map((c) => c.family)).size, 12);
assert.equal(saved.module_sha256, native.module_sha256);
assert.equal(saved.compiled_source_sha256, native.source_sha256);
let comparisons = 0,
  plans = 0;
for (const [name, p] of Object.entries(saved.programs)) {
  assert.equal(
    crypto.createHash("sha256").update(p.source).digest("hex"),
    p.source_sha256,
    name,
  );
}
for (const c of saved.cases) {
  assert.equal(Object.keys(c.methods).length, 8);
  for (const [method, result] of Object.entries(c.methods)) {
    plans++;
    assert.equal(result.caught, actualOutcomes.get(c.id + "|" + method));
    assert.ok(result.extra.length <= 3);
    assert.equal(
      new Set(result.extra.map((r) => JSON.stringify(r.args))).size,
      result.extra.length,
    );
    for (const extra of result.extra)
      assert.ok(
        !c.original.some(
          (r) => JSON.stringify(r.args) === JSON.stringify(extra.args),
        ),
      );
    for (const row of [...c.original, ...result.extra]) {
      comparisons++;
      const a = receipts.get(row.reference_id),
        b = receipts.get(row.candidate_id);
      assert.deepEqual(row.args, a.args);
      assert.deepEqual(row.args, b.args);
      assert.deepEqual(row.reference, a.outputs);
      assert.deepEqual(row.candidate, b.outputs);
      assert.equal(
        row.different,
        JSON.stringify(a.outputs) !== JSON.stringify(b.outputs),
      );
      assert.equal(row.different, Boolean(evaluateGuard(c.guard, row.args)));
    }
  }
}
const overview = read("website/data/overview.json");
assert.deepEqual(overview.methods, raw.methods);
assert.deepEqual(overview.scope, raw.scope);
assert.equal(overview.primary.gain, raw.primary.gain);
assert.deepEqual(overview.primary.interval95, raw.primary.interval95);
assert.equal(overview.primary.target_met, true);
for (const method of PRIMARY_METHODS) assert.ok(overview.methods[method]);
assert.equal(evaluateGuard(["mod", ["v", 0], 17], [-6]), 11);
assert.equal(evaluateGuard(["mod", ["v", 0], 19], [-12]), 7);
assert.equal(outcomeName(null), "Unresolved execution");
assert.equal(
  read("website/data/diagnostic.json").observations.experiment_status,
  "partial/unresolved",
);
const report = {
  cases: saved.cases.length,
  plans,
  native_comparison_views: comparisons,
  source_hashes: 17,
  result: "pass",
  scope:
    "Static export and browser-model logic; no browser or new native execution",
};
console.log(JSON.stringify(report, null, 2));
