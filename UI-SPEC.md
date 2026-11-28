# The sixth input

Written before frontend implementation. Research remains frozen separately in 42 scientific paths; this application replays their saved evidence.

## Direction

Product: a code-equivalence workbench for inspecting what five supplied tests miss, what a bounded extra-input search finds, and whether an execution receipt belongs to the request.

Character: exact, tactile, inquisitive.

World: a compiler test bench, with punched test positions, aligned source lines, and a stamped receipt that can be traced back to an input.

Moments: one large input-to-output drawing carries the opening; the workbench exposes actual selected probes and observed return values. A small domain map and a family-by-method comparison explain the aggregate result.

Signature: five punched positions and one movable sixth-input marker. The marker moves only when its meaning changes; it is not an ambient animation.

## Composition and tokens

Use a daylight graphite/paper surface, a near-black source panel, and restrained oxide-red evidence marks. Proposed tokens: background #f5f4ee, ink #272a2c, secondary #555b60, rule #c9ccca, source #24282b, source-text #f5f4ee, accent #97393d. Verify actual rendered contrast rather than assuming these values pass. No gradients, grain, glows, oversize badges, rainbow KPI cards, all-capital overlines, or decorative sparkles.

Chivo carries headings/body; IBM Plex Mono carries source and numerical figures. Self-host license-checked Latin WOFF2. Body 18px, compact labels 16px, source 15px; large heading clamp 48–96px, line-height 1.04. On phones heading 40–52px and body 18px. Sizes derive from a shared text scale, including SVG labels. Allow 200% text without clipped controls. Utilities use the proven shared source editor, own style-element ID, wrapped headers/actions, 44px icon targets, real accessible labels and Shift+Tab escape.

Desktop opening: asymmetric split, about45% type and55% evidence figure. Main action opens the saved case workbench; the secondary link opens methods/results. At 768px the diagram drops below the title; at 390px every substantive label remains readable, with full HTML legends below compact SVG geometry. Avoid shrinking a dense desktop chart into unreadable type.

Spacing uses 4px steps: 16/24px inside groups, 32/48px between related blocks, 80/112px between narrative sections. Controls have modest 6px radii; the main workbench has a structural frame rather than repeated rounded cards. Long code/table content gets a named, focusable internal scroller and a visible cue. The page itself must fit the viewport.

## Reading order and content

1. A short concrete headline, one paragraph explaining the finite-test problem, and an honest saved-run diagram. No improvement number is invented before results.
2. The frozen primary comparison, including the target and interval, with a bar comparison and a compact visible limitation. If the target fails, say so directly.
3. The saved workbench: six method choices in a wrapping radio group; family/kind filters; a searchable case queue with an empty state; original inputs, extra inputs, paired typed outputs, source and guard inspection; an input-domain map; finite replay controls; source/hash/download links.
4. A clearly separate authored live toy for moving a hidden equality guard and testing another input in the browser. It is a JavaScript model, not a live Dafny or cvc5 service. Include an equivalent setting, reveal/reset and matching numerical explanation.
5. Execution-receipt fault inspection using actual saved diagnostic results. Selecting stale ID, arguments, module or output shape shows which obligation fails; do not conflate this secondary diagnostic with the primary policy comparison.
6. A compact methods/scope section with details available on demand:17sources/12families, authored mutants, shared budgets, no full six-check reconstruction, toolchain difference, validation and licensed sources. Footer credits Harsh Kashyap with Codex assistance and links the repository/paper. No application, SOP or availability statement.

Default saved case is `abs--singleton`, fixed during UI planning. The illustration does not replace the all-case comparison. Filters may select a different real case but cannot invent a result. Each method's numerical bar uses its actual equal-family rate; raw case counts are separately labeled. The bootstrap interval compares cvc5 with the strongest aggregate fixed control, not a conveniently weaker baseline.

## Motion and interactions

The opening drawing can enter once over 600ms using transform/stroke changes. Text is immediately readable. The saved replay steps through actual input receipts over a finite sequence, with Play/Pause/Reset and a static reduced-motion alternative. State change uses 120–180ms opacity/transform only when it helps track the moved probe. No looping pulses, autoplay counters, typewriter headlines or motion that changes a scientific value.

Pointer, keyboard and touch reach the same controls. Native radio/select/range semantics are preferred. Status announcements summarize user-driven selection/replay completion; they do not read every animation frame. Source disclosures, chart tables, downloads, filters, empty search, authored exercises, utilities, source-modal Back/Cancel and 200% controls are included in the native interaction inventory.

## Required states and validation

An initial fetch failure exposes Retry with a useful explanation, no invented zero scores. Optional case-data failure preserves the overview and clearly disables unavailable saved playback. Empty filters expose Clear filters. Unknown, unresolved, no-difference-found and counterexample are separate states. Receipt failures never look like valid equivalence results.

Before publication: native/CUA screenshots at 1440/768/390 plus 390 at 200% text; every component/state exercised; independent observable-pixel Unslop review; axe on opening, expanded workbench and editor; measured page weight and official hosted mobile/desktop PageSpeed. Record actual tested scope and gaps such as spoken VoiceOver, physical device and print rendering. Keep private QA captures out of the publication allowlist.

Design guidance: current local UI skill (Normal mode), Unslop by Damir Sokolovsky (CC BY 4.0), and the selected UI Skills baseline/accessibility/motion-performance guides via `npx ui-skills@0.2.4`. User authorization to assume routine choices removes the skill's optional direction-approval pause.
