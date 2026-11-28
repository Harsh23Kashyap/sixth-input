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

## Hosted performance

The [official PageSpeed Insights report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-sixth-input/bic1vkwxphj33qiwgypw6i) was inspected in both mobile and desktop tabs. Its displayed time is November 28, 2026, 7:34:22 PM GMT+5:30, using Lighthouse 13.6.0 against public commit `13731ff8a19bca09c9815dc02064bd605216ae8b`.

| Lab configuration | Performance | Accessibility | Best practices | SEO | FCP | LCP | Speed Index | TBT | Displayed CLS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mobile, emulated Moto G Power / Slow 4G | 100 | 100 | 100 | 100 | 964 ms | 964 ms | 964 ms | 0 ms | 0.001 |
| Desktop, emulated desktop / custom throttling | 100 | 100 | 100 | 100 | 277 ms | 277 ms | 476 ms | 0 ms | 0.003 |

The millisecond timings come from the report's calculator links; the nonzero CLS values are retained from the displayed report because those links round CLS to zero. These are one set of lab measurements, not field Core Web Vitals or a performance guarantee. CrUX showed “No Data.” The automated accessibility score does not certify spoken screen-reader use or resolve the manual gaps below. The final documentation update changes no website runtime asset from the measured commit.

## Scope and known gaps

The saved application is static. The source editor/download is a local presentation tool; downloading it does not package module interactivity or the sibling fonts. The authored exercise is explicitly JavaScript rather than a live compiler/solver service.

Spoken VoiceOver/NVDA, a physical mobile device, OS-level reduced-motion toggling, clipboard contents, rendered print/PDF and every rich-text formatting submenu were not tested. Reduced-motion handling and finite animation stop conditions are implemented; implementation review is distinct from those unperformed manual checks.

The first hosted CI attempt failed during Python setup: the moving `ubuntu-latest` image was Ubuntu 26.04, for which the official action manifest had no Python 3.11.14 build. The workflow now pins Ubuntu 24.04, which has the required build; the scientific Python version and frozen files are unchanged.

[CI and Pages run 46106446437](https://github.com/Harsh23Kashyap/sixth-input/actions/runs/46106446437) passed at commit `13731ff8a19bca09c9815dc02064bd605216ae8b`. It verified all 42 frozen files, ran the 15-test suite with the one native compiler fixture explicitly skipped, recounted saved evidence and rebuilt the application. The original native experiment was not rerun in CI. All 21 served runtime files returned HTTP 200 and matched that commit's Git blobs byte for byte, including data, font notices and standalone figures. Later documentation-only publication commits retain those exact runtime bytes; their hosted workflow state is checked separately at delivery.
