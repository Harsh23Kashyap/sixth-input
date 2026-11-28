# A bounded extra-input search for Clover's execution check

The frozen cvc5-guided search found a native output difference in all 68 authored rare-input cases. Its equal-family catch rate was 100%, compared with 86.11% for the strongest fixed primary control, model-aware random search. The difference was +13.89 percentage points, with a paired 12-family bootstrap interval of [+4.17, +18.75] points. It met the prespecified 10-point target and positive lower-endpoint criterion. All 34 constructed equivalent cases retained matching outputs; no primary receipt or independent-oracle error was observed.

This is a narrow component result. The candidates are authored guarded output changes that deliberately avoid the five released inputs. All methods can inspect that visible guard grammar. This is not a natural distribution of LLM mistakes, an automatic frontend for arbitrary Dafny, or a reproduction of Clover's six-check acceptance pipeline. The paper already discusses stronger code-equivalence testing as future work; the contribution here is its concrete bounded implementation, strong controls, native confirmations and inspectable application.

## Actual comparison

The 17 released scalar programs form 12 semantic families, with related swap/triple implementations grouped. Each search receives the same five original inputs and at most three distinct new native input comparisons. Model-aware controls inspect up to 2,048 points under the same 1-second search deadline; SMT receives the same bounds/guard and remaining-time budget. Compilation and oracle-only calls are separately accounted.

| Method | Stress differences found | Equal-family catch rate | All non-equivalences found | Equivalent cases rejected |
| --- | ---: | ---: | ---: | ---: |
| Five released inputs |0/68|0%|34/102|0/34|
| Three uniform native probes |1/68|2.08%|35/102|0/34|
| Literal/boundary search |54/68|81.25%|88/102|0/34|
| Model-aware exhaustive search |54/68|79.17%|88/102|0/34|
| Model-aware random search, primary seed |58/68|86.11%|92/102|0/34|
| cvc5-guided search |68/68|100%|102/102|0/34|

Raw counts and equal-family rates have different denominators: aliases receive no extra independent family weight. The original five-input stress score is zero by construction, not an estimate of Clover's real failure rate. Its 34 other catches are the unconditional and first-original-input changes.

Prespecified random-seed sensitivity rates were 80.56% and 86.81%. They remain sensitivity results; neither replaces the frozen primary seed/comparator. The bootstrap reselects the strongest aggregate fixed control within each of its 1,000 paired family draws. It describes this small authored collection rather than generalizing to arbitrary programs or deployed model errors.

## Execution and cost

The official Dafny 4.11 Python backend compiled the 17 reference methods and 136 wrappers successfully. The worker made 2,699 unique method invocations: 2,695 requested by at least one policy and four additional validation-only requests. The 102 prespecified non-equivalence witnesses were confirmed by actual paired outputs. Every native output was independently checked against a separate scalar implementation; all 1,088 policy plans and 1,000 bootstrap draws recounted exactly.

The local search orchestration took 92.601 seconds, shared compilation 8.200 seconds, and the worker process 0.884 seconds. The sum of its timed lookup/call intervals was 11.444 milliseconds. These are different measurements; they are not service latency or a controlled compiler/library speed comparison. Per-policy call counts charge the full planned comparisons even when the actual worker memoizes shared requests. Cached interval sums are counterfactual accounting, not fresh independent per-policy timings.

cvc5 made 287 calls: 209 SAT, 77 UNSAT and one UNKNOWN timeout. On `triple2--coupled`, two valid native-confirmed inputs were found before its third call timed out. The counterexample remains valid; the search is not represented as a completed equivalence proof. Several control searches also crossed the requested deadline between checks. The largest observed per-case search time was 1,053.895 ms. All statuses, elapsed values, evaluated points and overruns remain in the saved plans.

## A separate diagnostic remains partial

The isolated pinned legacy parser compared equal strings for both runs in each of three benign failure pairs: compile error, runtime error and timeout. Exit-code guards accepted none of those pairs. A real typed-worker invocation returned 42; five corrupted ID/argument/module/type/shape receipts were rejected.

The CLI positive control was not fully usable: its first invocation timed out at the frozen 12-second limit, while its second completed successfully. The original strict diagnostic checker therefore fails. The secondary diagnostic is **partial/unresolved**, with an explicitly post-exposure recount; it is not reported as passed. No native run was repeated and no timeout was relaxed to improve that outcome. See [AMENDMENTS.md](AMENDMENTS.md).

These observations establish component behavior under the recorded wrapper/toolchain. They do not show that all six Clover checks would accept a faulty program. Hardened receipts were common to every primary arm, so the diagnostic correction cannot explain the relative primary catch-rate gain.

## Next useful work

The next substantive test would replace visible guarded wrappers with independently generated reconstruction errors, add heap/sequence methods, and evaluate a declared symbolic frontend under the same native-confirmation rule. That would require new source eligibility, coverage and execution budgets frozen before outcomes. The current result should not be stretched to cover it.
