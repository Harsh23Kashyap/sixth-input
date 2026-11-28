# Post-run diagnostic classification

The primary study and its independent validator were frozen before execution at `6ca82fc09467abca8aa7a6fccfe0334086787c3b`, with the prospective manifest committed at `f59a1a6ab4798657166225681d789eb96307d7ff`. All 42 scientific files remain unchanged. The primary run is independently validated and its comparison, outcomes and statistics are not amended.

Exposure boundary: this addition was written **after** observing the primary results and all secondary process/receipt fixtures. It is a descriptive classification of the recorded diagnostic, not a new prospective experiment or a replacement for the frozen checker.

The frozen secondary checker requires both runs of its positive CLI fixture to finish successfully. The first run timed out at the declared 12-second budget after the compiler header, while the second returned 42 and exit 0 in 7.381 seconds. The strict checker therefore fails its positive-control requirement. That failing checker, its private stdout/stderr report, the raw process transcripts and every original result byte are retained. No timeout was relaxed, no native fixture was rerun to obtain a favorable control, and no failure was deleted.

The CLI diagnostic is consequently **partial/unresolved**. The actual evidence still supports narrower recounts: the two executions in each of the three intended failure pairs compare equal under the isolated pinned legacy parser; exit-code guards accept none of those pairs. A separate real compiled typed-worker invocation returned 42, and its five deliberately corrupted provenance/output receipts were rejected. That typed fixture is not a substitute for the missing second successful CLI control.

The additive `scripts/check_diagnostic_observations.py` independently checks those observations and writes a report whose experiment status remains partial. It does not import the production parser/guard/checker, execute Dafny, change inputs or claim that the entire secondary diagnostic passed. Neither this diagnostic nor the primary study reconstructs Clover's six-check pipeline.

Exact pre-addition result hashes are recorded in `results/original-evidence-hashes.json`. The primary manifest and all original data are checked again after the addition. The site must show primary and secondary evidence separately, including the cold-start timeout and the unresolved CLI positive control.
