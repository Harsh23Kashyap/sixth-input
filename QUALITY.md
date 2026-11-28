# Quality checks and delivery state

The scientific run and independent recount are documented separately in [VALIDATION.md](VALIDATION.md). This file records application checks; it does not turn a saved-data or axe check into a new native experiment or spoken screen-reader test.

## Confirmed checks

The static export checker verifies all 136 cases, 1,088 policy views, 8,026 input/output comparison views and 17 source hashes against the original native receipts. It also checks negative Euclidean modulo against the independently recorded guard behavior. The authored live exercise is covered by the native Find/equivalent/reset checks below; a redundant loop that restated its own formula was removed rather than counted as independent validation. These are code/data checks, not browser interaction claims.

Native IAB interactions verified actual 1440/768/390 viewport widths with matching document widths. At 200% text the body is 36px and select controls 32px. The six primary policies, both random sensitivities, empty search/clear, equivalent and two-input cases, pagination, next/previous, saved 37/38 pair, Replay/Pause/Reset, live exercise and source editor were exercised. A real downloaded case JSON matched all six saved pairs, search metadata and the compiled-module hash.

The editor's own stylesheet was inspected, applied with Control/Command+Enter and restored with Cancel. Shift+Tab reached Back; the four editing actions fit the phone width. The skip link stayed above the viewport until focused, then entered the workbench. These checks use native interaction/read-only rendered state. A long ten-fault loop lost its intermediate observations to a tool timeout. A subsequent, separately recorded ten-state diagnostic matrix passed through owned DOM-event fixtures in CUA; it is not described as ten native pointer interactions.

The audit found and repaired concrete issues: initially unnamed sliders; naming on a generic input container; a nested complementary landmark; intrinsic grid expansion when long receipt JSON was disclosed; and case-queue metadata wrapping at larger text. Intentional internal code/table scrolling is retained. Declared palette calculations repaired field borders to 3.33:1, model-region contrast to 3.29:1, and the dark focus ring to 9.02:1. Text contrast includes 13.11:1 for primary ink and 6.25:1 for secondary text on paper.

Desktop expanded axe reports zero violations and 49 passes, with four contrast items requiring manual review. The phone fixture at 200% text, with every disclosure expanded, reports zero violations and 54 passes; 71 contrast items are incomplete, largely in internally scrolling content. Its frame and document widths are both 390px. The source editor fixture reports zero violations and 20 passes, with its line gutter requiring contrast review. Three authored 503 evidence failures and their Retry actions passed in the private development harness. The final oversized-text/editor geometry and observed palette review are still being completed before publication. No final accessibility pass or hosted performance score is claimed here yet.

## Scope and known gaps

The saved application is static. The source editor/download is a local presentation tool; downloading it does not package module interactivity or the sibling fonts. The authored exercise is explicitly JavaScript rather than a live compiler/solver service.

Spoken VoiceOver/NVDA, a physical mobile device, OS-level reduced-motion toggling, clipboard contents, rendered print/PDF and every rich-text formatting submenu were not tested. Reduced-motion handling and finite animation stop conditions are implemented; implementation review is distinct from those unperformed manual checks.

GitHub CI, Pages publication, hosted byte matching and official mobile/desktop PageSpeed have not yet been observed for this repository. The workflow recounts saved evidence and browser-model logic; a compiler fixture is skipped when the pinned compiler is absent, and the original source-case experiment is never rerun in CI.
