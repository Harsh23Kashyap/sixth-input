# Quality checks and delivery state

The scientific run and independent recount are documented separately in [VALIDATION.md](VALIDATION.md). This file records application checks; it does not turn a saved-data or axe check into a new native experiment or spoken screen-reader test.

## Confirmed checks

The static export checker verifies all 136 cases, 1,088 policy views, 8,026 input/output comparison views and 17 source hashes against the original native receipts. It also checks negative Euclidean modulo against the independently recorded guard behavior. The authored live exercise is covered by the native Find/equivalent/reset checks below; a redundant loop that restated its own formula was removed rather than counted as independent validation. These are code/data checks, not browser interaction claims.

Native IAB interactions verified actual 1440/768/390 viewport widths with matching document widths. At 200% text the body is 36px and select controls 32px. The six primary policies, both random sensitivities, empty search/clear, equivalent and two-input cases, pagination, next/previous, saved 37/38 pair, Replay/Pause/Reset, live exercise and source editor were exercised. A real downloaded case JSON matched all six saved pairs, search metadata and the compiled-module hash.

The editor's own stylesheet was inspected, applied with Control/Command+Enter and restored with Cancel. Shift+Tab reached Back; the four editing actions fit the phone width. The skip link stayed above the viewport until focused, then entered the workbench. These checks use native interaction/read-only rendered state. A long ten-fault loop lost its intermediate observations to a tool timeout. A subsequent, separately recorded ten-state diagnostic matrix passed through owned DOM-event fixtures in CUA; it is not described as ten native pointer interactions.

The audit found and repaired concrete issues: initially unnamed sliders; naming on a generic input container; a nested complementary landmark; intrinsic grid expansion when long receipt JSON was disclosed; and case-queue metadata wrapping at larger text. The two-input plot now includes enough canvas for its left labels. Large headings can wrap at 250% text. Intentional internal code/table scrolling is retained. Native ArrowRight moved the long diagnostic scroller by 40px. Case selection retains keyboard focus, and Next crosses the first 20-case page boundary while retaining its own focus.

Final native phone geometry at 250% text has a 45px body font, all seven disclosures expanded and matching 390px viewport/document widths. The heading occupies 358px without horizontal expansion; the two-input plot labels stay inside its canvas. The audit restored the 1280px viewport and 100% text afterward.

Whole-document axe reports zero violations in each saved state: desktop expanded (49 passes, four incomplete contrast nodes); phone 200% expanded (54/71); phone 250% expanded (54/94); phone 200% editing (53/74); and source editor (20/1). These are development-harness state fixtures, not spoken assistive-technology tests. Three authored 503 evidence failures and their Retry actions passed in the same private harness.

Five observed foreground/background pairs were independently checked at 13.11:1, 6.25:1, 3.33:1, 10.37:1 and 9.02:1. They cover primary text and axis labels, the field boundary, the hero annotation and the dark focus ring. The declared model-region contrast is 3.29:1. A complete manual review of every axe-incomplete node remains unperformed; zero automated violations is not an accessibility certification.

## Scope and known gaps

The saved application is static. The source editor/download is a local presentation tool; downloading it does not package module interactivity or the sibling fonts. The authored exercise is explicitly JavaScript rather than a live compiler/solver service.

Spoken VoiceOver/NVDA, a physical mobile device, OS-level reduced-motion toggling, clipboard contents, rendered print/PDF and every rich-text formatting submenu were not tested. Reduced-motion handling and finite animation stop conditions are implemented; implementation review is distinct from those unperformed manual checks.

The first hosted CI attempt failed during Python setup: the moving `ubuntu-latest` image was Ubuntu 26.04, for which the official action manifest had no Python 3.11.14 build. The workflow now pins Ubuntu 24.04, which has the required build; the scientific Python version and frozen files are unchanged. Successful CI, Pages publication, hosted byte matching and official mobile/desktop PageSpeed have not yet been observed for this repository. The workflow recounts saved evidence and browser-model logic; a compiler fixture is skipped when the pinned compiler is absent, and the original source-case experiment is never rerun in CI.
