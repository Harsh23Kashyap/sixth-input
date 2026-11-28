# Validation record

Scientific inputs were committed before source-case searches at `6ca82fc09467abca8aa7a6fccfe0334086787c3b`. The 42-path prospective hash manifest was committed at `f59a1a6ab4798657166225681d789eb96307d7ff`; its SHA256 is `2438e7f2b2a730f46001a8cf6682951866ea231ad399483a67ad7363a2653c0f`. All 42 frozen files and their committed Git blobs were reverified after the primary run. No source case was scored before that freeze.

Before scoring, 15 meaningful tests passed, including an actual independently authored Dafny multi-output/Boolean fixture, new-input exclusion in every arm, SAT/UNSAT/UNKNOWN/deadline handling, label noninterference, source grouping/preconditions, typed/provenance failures, missing/malformed/nonzero/timeout workers, an actual temporary-Git freeze followed by mutation, duplicate-outcome corruption, nonfinite timing rejection, independent scalar-output corruption and comparator re-max bootstrap behavior. Root independently reran all 15 tests with no skips. Black 26.5.1 formatting preserved Python ASTs after explicit unused-name removal; Ruff's unused checks passed. These checks precede the frozen experiment.

The primary run completed once. Its independent checker imports no production selector, oracle or native-comparison function. It independently recounts:

- 17 source programs, 12 related families and 136 authored cases, including 68 stress non-equivalences and 34 equivalences;
- all 1,088 policy plans, their original-input exclusion, exact search prefixes/budgets, model-visible guards and finite nonnegative timings;
- all 2,699 typed native outputs and request/source/module/argument provenance;
- 102 prespecified actual native difference witnesses and scalar-reference parity;
- all case/policy key identities, denominators, raw catches and equal-family rates;
- all 1,000 paired bootstrap draws, comparator re-max, interval and primary decision.

That checker passed. It audits saved search receipts rather than pretending wall-clock-limited search choices are deterministically regenerated on another machine. Native execution used the official checksum-verified Dafny 4.11 Python backend, not the paper's old 4.0 / Z3 backend or a paid reconstruction model.

The separate frozen CLI/receipt diagnostic ran once. Its original strict checker **failed** because one of two positive CLI runs timed out. Raw transcripts, failing-checker stdout/stderr, all original results and exact hashes are preserved. The authorized additive post-exposure recount classifies the diagnostic as partial and checks only its actual failure-pair and typed-worker observations. This does not weaken or replace the original strict criterion, and it does not change the independently validated primary outcome. See [AMENDMENTS.md](AMENDMENTS.md) and `results/diagnostic-observations.json`.

Research validation is separate from frontend QA, GitHub CI and hosted delivery. Those later checks will be reported in a separate quality record with exact tested commits. No spoken screen-reader, browser/performance, CI or publication pass is implied by this scientific validation record.
