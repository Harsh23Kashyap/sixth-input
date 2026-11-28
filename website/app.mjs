import {
  METHOD_NAMES,
  PRIMARY_METHODS,
  FAMILY_NAMES,
  KIND_NAMES,
  evaluateGuard,
  formatArgs,
  formatOutputs,
  percent,
  outcomeName,
  toyOutput,
  findToyInput,
} from "./model.mjs";

const $ = (id) => document.getElementById(id);
const escape = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
let overview = null,
  saved = null,
  diagnostic = null,
  pendingCases = null;
const state = {
  case: "abs--singleton",
  policy: "cvc5",
  seed: "20261128",
  family: "all",
  cohort: "stress",
  query: "",
  shown: 20,
  step: 0,
  playing: false,
  timer: null,
  fault: "compile_error",
};
const descriptions = {
  original:
    "The five released inputs only. The rare-input cohort excludes those arguments by construction.",
  boundary:
    "Code-aware literal values, their neighbors and boundaries; up to 2,048 model checks and three new native inputs.",
  exhaustive:
    "The same visible bounded model, searched in increasing distance from zero; at most 2,048 checks and three new native inputs.",
  random:
    "Seeded model-aware search of up to 2,048 distinct legal points; at most three new native inputs. Sensitivity seeds stay separate.",
  cvc5: "cvc5 searches the same bounded guard visible to the model-aware controls. Each proposed difference is checked against actual compiled outputs.",
  uniform:
    "Three seeded uniform native inputs, without model-aware search. This is the weaker secondary control.",
};

async function fetchJSON(path) {
  const response = await fetch(path);
  if (!response.ok)
    throw new Error(`Evidence request returned ${response.status}`);
  return response.json();
}
function setText(id, value) {
  const node = $(id);
  if (node && node.textContent !== String(value)) node.textContent = value;
}
function seedPolicy() {
  return state.policy === "random" && state.seed !== "20261128"
    ? `random-${state.seed}`
    : state.policy;
}
function selectedCase() {
  return saved?.cases.find((c) => c.id === state.case);
}
function selectedRows(c = selectedCase()) {
  return c ? [...c.original, ...c.methods[seedPolicy()].extra] : [];
}
function stopReplay() {
  clearInterval(state.timer);
  state.timer = null;
  state.playing = false;
  if ($("replay-play")) $("replay-play").disabled = false;
  if ($("replay-pause")) $("replay-pause").disabled = true;
}
function syncTextSize() {
  const scale =
    parseFloat(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    ) || 1;
  document.documentElement.classList.toggle("large-type", scale > 1.3);
}
function renderOverview() {
  if (!overview) return;
  $("overview-loading").hidden = true;
  $("overview-error").hidden = true;
  const methods = [...PRIMARY_METHODS, "random-20261129", "random-20261130"];
  $("method-table").tBodies[0].innerHTML = methods
    .map((key) => {
      const m = overview.methods[key];
      return `<tr><th scope="row">${METHOD_NAMES[key]}</th><td class="num">${m.stress_caught} / 68</td><td class="num">${percent(m.stress_family_mean)}</td><td class="num">${m.charged_native_invocations.toLocaleString("en-US")} calls</td></tr>`;
    })
    .join("");
  $("family-table").innerHTML =
    `<caption>Equal-family stress catch rates by method</caption><thead><tr><th scope="col">Source family</th>${PRIMARY_METHODS.map((k) => `<th scope="col">${escape(METHOD_NAMES[k])}</th>`).join("")}</tr></thead><tbody>${overview.family_order
      .map(
        (family, index) =>
          `<tr><th scope="row">${FAMILY_NAMES[family]}</th>${PRIMARY_METHODS.map(
            (key) => {
              const v = overview.methods[key].stress_family_rates[index];
              return `<td data-level="${v > 0.9 ? "high" : "low"}" style="--level:${v * 0.22}">${percent(v)}</td>`;
            },
          ).join("")}</tr>`,
      )
      .join("")}</tbody>`;
}
async function loadOverview() {
  $("overview-loading").hidden = false;
  $("overview-error").hidden = true;
  try {
    overview = await fetchJSON("data/overview.json");
    renderOverview();
  } catch {
    $("overview-loading").hidden = true;
    $("overview-error").hidden = false;
  }
}
function matchingCases() {
  if (!saved) return [];
  const query = state.query.toLowerCase().trim();
  return saved.cases.filter((c) => {
    if (state.family !== "all" && c.family !== state.family) return false;
    if (state.cohort === "stress" && !c.stress) return false;
    if (state.cohort === "equivalent" && c.non_equivalent) return false;
    if (state.cohort === "ordinary" && !["always", "first"].includes(c.kind))
      return false;
    return (
      !query ||
      `${c.program} ${FAMILY_NAMES[c.family]} ${KIND_NAMES[c.kind]}`
        .toLowerCase()
        .includes(query)
    );
  });
}
function renderQueue() {
  if (!saved) return;
  const cases = matchingCases();
  if (cases.length && !cases.some((c) => c.id === state.case)) {
    state.case = cases[0].id;
    state.step = 0;
    stopReplay();
  }
  $("case-list").innerHTML = cases
    .slice(0, state.shown)
    .map(
      (c) =>
        `<button type="button" class="case-button" data-case="${c.id}" aria-current="${c.id === state.case}"><span>${FAMILY_NAMES[c.family]}</span><small>${escape(c.program)} · ${KIND_NAMES[c.kind]}</small></button>`,
    )
    .join("");
  setText(
    "queue-count",
    `${Math.min(state.shown, cases.length)} of ${cases.length} matching cases shown`,
  );
  $("load-more").hidden = state.shown >= cases.length;
  $("queue-empty").hidden = cases.length > 0;
  $("case-detail").hidden = cases.length === 0;
  if (cases.length) renderCase();
}
async function loadCases() {
  if (saved) {
    renderQueue();
    return;
  }
  if (pendingCases) return pendingCases;
  $("case-loading").hidden = false;
  $("case-error").hidden = true;
  pendingCases = (async () => {
    try {
      saved = await fetchJSON("data/cases.json");
      if (
        saved.cases.length !== 136 ||
        Object.keys(saved.programs).length !== 17
      )
        throw new Error("Incomplete case evidence");
      $("case-loading").hidden = true;
      $("bench-body").hidden = false;
      $("family-filter").innerHTML =
        '<option value="all">All families</option>' +
        Object.keys(FAMILY_NAMES)
          .sort((a, b) => FAMILY_NAMES[a].localeCompare(FAMILY_NAMES[b]))
          .map((k) => `<option value="${k}">${FAMILY_NAMES[k]}</option>`)
          .join("");
      $("family-filter").value = state.family;
      renderQueue();
    } catch {
      saved = null;
      $("case-loading").hidden = true;
      $("case-error").hidden = false;
      $("bench-body").hidden = true;
    } finally {
      pendingCases = null;
    }
  })();
  return pendingCases;
}
function renderCase() {
  const c = selectedCase();
  if (!c) return;
  const program = saved.programs[c.program],
    method = c.methods[seedPolicy()],
    rows = selectedRows(c);
  state.step = Math.max(0, Math.min(state.step, rows.length - 1));
  setText("case-title", `${FAMILY_NAMES[c.family]} / ${KIND_NAMES[c.kind]}`);
  setText(
    "case-description",
    `${c.program} · ${c.non_equivalent ? "Authored non-equivalent" : "Constructed equivalent"} · ${c.stress ? "Rare-input stress cohort" : c.non_equivalent ? "Original-input change" : "Equivalent control"}`,
  );
  setText("outcome-title", outcomeName(method.caught));
  setText(
    "outcome-note",
    method.caught
      ? "A recorded differing return is a witness"
      : method.caught === null
        ? "Missing or unusable execution evidence"
        : "Matching finite tests do not prove equivalence",
  );
  $("case-outcome").classList.toggle("found", method.caught === true);
  $("input-track").innerHTML = rows
    .map(
      (row, index) =>
        `<button type="button" class="input-token${index >= 5 ? " extra" : ""}" data-step="${index}" aria-current="${index === state.step ? "step" : "false"}" aria-label="${index >= 5 ? "Extra" : "Original"} input ${formatArgs(row.args)}">${escape(formatArgs(row.args))}</button>`,
    )
    .join("");
  setText(
    "search-count",
    state.policy === "cvc5"
      ? "Not instrumented"
      : method.evaluated_points.toLocaleString("en-US"),
  );
  setText("solver-count", String(method.solver_calls));
  setText("search-time", `${method.search_ms.toFixed(2)} ms`);
  setText("extra-count", `${method.extra.length} / 3`);
  const statuses = method.solver_statuses.length
    ? method.solver_statuses.join(" → ")
    : state.policy === "original"
      ? "No additional search"
      : state.policy === "uniform"
        ? "No model search"
        : "Recorded finite model search";
  setText(
    "search-status",
    `${statuses}${method.deadline_overrun ? " · actual deadline overrun recorded" : ""}${method.fallback ? " · no search witness returned; fallback inputs tested" : ""}. Local implementation time, not a serving benchmark.`,
  );
  $("seed-field").hidden = state.policy !== "random";
  $("random-seed").value = state.seed;
  setText("reference-source", program.source);
  setText("wrapper-source", c.wrapper_source);
  setText(
    "source-digest",
    `Reference SHA256 ${program.source_sha256} · Compiled module SHA256 ${saved.module_sha256}`,
  );
  $("input-table").tBodies[0].innerHTML = rows
    .map(
      (r, i) =>
        `<tr><th scope="row" class="mono">${escape(formatArgs(r.args))}</th><td>${i < 5 ? "Original" : "Extra"}</td><td class="mono">${escape(formatOutputs(r.reference))}</td><td class="mono">${escape(formatOutputs(r.candidate))}</td><td>${r.different ? "Different return" : "Matched this input"}</td></tr>`,
    )
    .join("");
  const matches = matchingCases(),
    index = matches.findIndex((row) => row.id === c.id);
  $("previous-case").disabled = index <= 0;
  $("next-case").disabled = index >= matches.length - 1;
  renderStep();
  renderMap(c, program, method);
}
function renderStep() {
  const c = selectedCase(),
    row = selectedRows(c)[state.step];
  if (!row) return;
  setText("reference-output", formatOutputs(row.reference));
  setText("candidate-output", formatOutputs(row.candidate));
  setText("reference-id", `Request ${row.reference_id.slice(0, 16)}…`);
  setText("candidate-id", `Request ${row.candidate_id.slice(0, 16)}…`);
  $("candidate-receipt").classList.toggle("changed", row.different);
  document
    .querySelectorAll("#input-track [data-step]")
    .forEach((button) =>
      button.setAttribute(
        "aria-current",
        Number(button.dataset.step) === state.step ? "step" : "false",
      ),
    );
  setText(
    "replay-status",
    `${state.step < 5 ? "Original" : "Extra"} input ${formatArgs(row.args)}: ${row.different ? "the recorded outputs differ" : "the recorded outputs match"}. ${state.step + 1} of ${selectedRows(c).length} input comparisons. Recorded Dafny Python-backend execution.`,
  );
}
function renderMap(c, program, method) {
  const svg = $("domain-map"),
    domains = program.domain,
    two = domains.length === 2;
  const X = (x) =>
    44 + ((x - domains[0][0]) / (domains[0][1] - domains[0][0])) * 236;
  const Y = (y) =>
    two
      ? 276 - ((y - domains[1][0]) / (domains[1][1] - domains[1][0])) * 232
      : 164;
  const inside = (args) =>
    args.every((x, i) => x >= domains[i][0] && x <= domains[i][1]);
  let marks = "",
    modelPath = "";
  for (let x = domains[0][0]; x <= domains[0][1]; x++) {
    if (two) {
      for (let y = domains[1][0]; y <= domains[1][1]; y++)
        if (evaluateGuard(c.guard, [x, y]))
          modelPath += `M${X(x).toFixed(2)},${Y(y).toFixed(2)}h2v-2h-2z`;
    } else if (evaluateGuard(c.guard, [x]))
      modelPath += `M${X(x).toFixed(2)},145h2v38h-2z`;
  }
  for (const row of c.original)
    if (inside(row.args))
      marks += `<circle cx="${X(row.args[0])}" cy="${Y(row.args[1])}" r="4" fill="#f5f4ee" stroke="#272a2c"/>`;
  for (const row of method.extra)
    marks += `<circle cx="${X(row.args[0])}" cy="${Y(row.args[1])}" r="4" fill="#97393d" stroke="#f5f4ee"/>`;
  const xTicks = [domains[0][0], 0, domains[0][1]].filter(
    (x, i, a) => a.indexOf(x) === i,
  );
  const yTicks = two ? [domains[1][0], domains[1][1]] : [];
  svg.setAttribute("viewBox", two ? "-32 0 352 320" : "0 100 320 140");
  svg.innerHTML = `<title>${escape(FAMILY_NAMES[c.family])}: bounded guard and selected inputs</title><desc>Tint shows the authored model guard. Circles show actual recorded inputs; the full domain was not executed.</desc><rect x="44" y="${two ? 44 : 120}" width="236" height="${two ? 232 : 88}" fill="#eae9e1" stroke="#c9ccca"/>${two ? '<path d="M44 160h236M162 44v232" stroke="#c9ccca" stroke-dasharray="3 5"/>' : '<path d="M44 164h236" stroke="#c9ccca"/>'}<path d="${modelPath}" fill="#b56a6d"/>${marks}${xTicks.map((x) => `<text x="${X(x)}" y="${two ? 306 : 232}" text-anchor="middle">${x}</text>`).join("")}${yTicks.map((y) => `<text x="35" y="${Y(y) + 4}" text-anchor="end">${y}</text>`).join("")}`;
  const outside = c.original.filter((row) => !inside(row.args)).length;
  setText(
    "map-caption",
    `${program.inputs[0].name}${two ? " / " + program.inputs[1].name : ""} input domain. Tint is the visible guard model; only marked input rows have native outputs.${outside ? " " + outside + " supplied input" + (outside > 1 ? "s are" : " is") + " outside these extra-input bounds and " + (outside > 1 ? "remain" : "remains") + " in the table." : ""}`,
  );
}
function playReplay() {
  if (!saved) return;
  stopReplay();
  state.step = 0;
  renderStep();
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    state.step = selectedRows().length - 1;
    renderStep();
    setText(
      "case-announcement",
      "Replay shown at its final input; reduced motion is enabled.",
    );
    return;
  }
  state.playing = true;
  $("replay-play").disabled = true;
  $("replay-pause").disabled = false;
  state.timer = setInterval(() => {
    if (state.step >= selectedRows().length - 1) {
      stopReplay();
      setText("case-announcement", "Recorded replay complete.");
      return;
    }
    state.step++;
    renderStep();
  }, 650);
}
function chooseCase(id, announce = true) {
  stopReplay();
  const queueHadFocus = $("case-list").contains(document.activeElement);
  state.case = id;
  state.step = 0;
  const index = matchingCases().findIndex((item) => item.id === id);
  if (index >= state.shown) state.shown = Math.ceil((index + 1) / 20) * 20;
  renderQueue();
  const list = $("case-list");
  const active = list.querySelector('[aria-current="true"]');
  if (active) {
    if (queueHadFocus) active.focus({ preventScroll: true });
    const row = active.getBoundingClientRect();
    const viewport = list.getBoundingClientRect();
    if (row.top < viewport.top) list.scrollTop -= viewport.top - row.top;
    else if (row.bottom > viewport.bottom)
      list.scrollTop += row.bottom - viewport.bottom;
  }
  if (announce)
    setText(
      "case-announcement",
      `${FAMILY_NAMES[selectedCase().family]}, ${KIND_NAMES[selectedCase().kind]} selected.`,
    );
}
function downloadCase() {
  const c = selectedCase();
  if (!c) return;
  const data = {
    case: c.id,
    policy: seedPolicy(),
    scientific_commit:
      overview?.scientific_commit || "6ca82fc09467abca8aa7a6fccfe0334086787c3b",
    module_sha256: saved.module_sha256,
    program: saved.programs[c.program],
    recorded_inputs: selectedRows(c),
    search: c.methods[seedPolicy()],
    scope: "Saved outputs, not a fresh compiler or solver execution",
  };
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "sixth-input-case.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function renderToy() {
  const input = Number($("toy-input").value),
    trigger = Number($("toy-trigger").value),
    equivalent = $("toy-equivalent").checked;
  const values = toyOutput(input, trigger, equivalent),
    different = values.reference !== values.candidate;
  setText("toy-input-value", input);
  setText("toy-trigger-value", trigger);
  setText("toy-code", equivalent ? "return 3 × x" : `if x = ${trigger}, add 1`);
  setText("toy-ref", values.reference);
  setText("toy-candidate", values.candidate);
  setText(
    "toy-verdict",
    different ? "A different return" : "This input matches",
  );
  setText(
    "toy-explain",
    different
      ? `Input ${input} is a witness in this authored JavaScript model.`
      : equivalent
        ? "The candidate is structurally unchanged in this authored exercise."
        : "A matching test alone does not reveal where the candidate changes.",
  );
}
async function loadDiagnostic() {
  try {
    diagnostic = await fetchJSON("data/diagnostic.json");
    $("diagnostic-error").hidden = true;
    renderFault();
  } catch {
    $("diagnostic-error").hidden = false;
    setText("fault-name", "Diagnostic evidence unavailable");
  }
}
function renderFault() {
  if (!diagnostic) return;
  const { evidence } = diagnostic;
  document
    .querySelectorAll("[data-fault]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.fault === state.fault),
      ),
    );
  const pair = evidence.process_pairs.find((r) => r.fixture === state.fault);
  let raw, note;
  if (pair) {
    const names = {
      success: "Positive CLI control · unresolved",
      compile_error: "Two parse failures",
      runtime_error: "Two runtime failures",
      timeout: "Two timed-out runs",
    };
    setText("fault-name", names[state.fault]);
    setText("fault-left-label", "Isolated legacy string comparison");
    setText("fault-right-label", "Exit / completion guard");
    setText(
      "fault-left",
      pair.legacy_equal ? "Equal strings" : "Different strings",
    );
    setText(
      "fault-right",
      state.fault === "success"
        ? "Unresolved positive pair"
        : pair.exit_guard_accepts
          ? "Usable matching runs"
          : "No usable output pair",
    );
    note =
      state.fault === "success"
        ? "The first positive-source run timed out at 12 seconds; the second returned 42. The strict diagnostic therefore fails its positive-control requirement and remains partial. No favorable rerun replaced it."
        : `Both recorded runs ${state.fault === "timeout" ? "timed out" : `exited with code ${pair.first.exit_code}`}. Their legacy parser results compare equal, but execution did not supply a usable successful pair. This is one component, not all six Clover checks.`;
    raw = {
      first: pair.first,
      second: pair.second,
      legacy_equal: pair.legacy_equal,
      exit_guard_accepts: pair.exit_guard_accepts,
      experiment_status: "partial/unresolved",
    };
  } else {
    const row = evidence.typed_faults.find((r) => r.fixture === state.fault);
    if (!row) return;
    const names = {
      valid: "A real successful typed receipt",
      stale_id: "A stale request ID",
      wrong_arguments: "Different arguments",
      wrong_module: "The wrong compiled module",
      truncated: "A missing output",
      wrong_type: "Boolean instead of integer",
    };
    setText("fault-name", names[state.fault]);
    setText("fault-left-label", "Receipt contents");
    setText("fault-right-label", "Typed request-bound guard");
    setText(
      "fault-left",
      row.receipt.outputs.length
        ? formatOutputs(row.receipt.outputs)
        : "No output",
    );
    setText(
      "fault-right",
      row.typed_guard_accepts ? "Usable receipt" : "Rejected receipt",
    );
    note =
      state.fault === "valid"
        ? "This separate compiled worker call actually returned 42 for input 41. It is one positive typed fixture; it does not repair the incomplete CLI positive control."
        : "This fault was authored from the real successful receipt. A matching-looking output cannot substitute for the expected request, arguments, compiled module and output type.";
    raw = {
      expected: evidence.typed_request,
      actual: row.receipt,
      typed_guard_accepts: row.typed_guard_accepts,
    };
  }
  setText("fault-note", note);
  setText("fault-raw", JSON.stringify(raw, null, 2));
}
function restored() {
  syncTextSize();
  renderOverview();
  renderToy();
  renderFault();
  if (saved) {
    $("bench-body").hidden = false;
    $("case-loading").hidden = true;
    $("family-filter").value = state.family;
    $("cohort-filter").value = state.cohort;
    $("case-search").value = state.query;
    renderQueue();
  }
}
document.addEventListener("click", (event) => {
  if (event.target.closest("#ui-content")?.isContentEditable) return;
  const button = event.target.closest("button");
  if (button?.dataset.case) {
    chooseCase(button.dataset.case);
    return;
  }
  if (button?.dataset.step !== undefined) {
    stopReplay();
    state.step = Number(button.dataset.step);
    renderStep();
    return;
  }
  if (button?.dataset.fault) {
    state.fault = button.dataset.fault;
    renderFault();
    return;
  }
  const id = button?.id;
  if (id === "hero-replay")
    document.querySelectorAll(".splitter circle").forEach((circle) =>
      circle.getAnimations().forEach((animation) => {
        animation.currentTime = 0;
        animation.play();
      }),
    );
  if (id === "retry-overview") loadOverview();
  if (id === "retry-cases") loadCases();
  if (id === "retry-diagnostic") loadDiagnostic();
  if (id === "load-more") {
    state.shown += 20;
    renderQueue();
  }
  if (id === "clear-filters") {
    state.family = "all";
    state.cohort = "stress";
    state.query = "";
    state.shown = 20;
    $("family-filter").value = "all";
    $("cohort-filter").value = "stress";
    $("case-search").value = "";
    renderQueue();
  }
  if (id === "previous-case" || id === "next-case") {
    const choices = matchingCases(),
      index =
        choices.findIndex((c) => c.id === state.case) +
        (id === "next-case" ? 1 : -1);
    if (choices[index]) chooseCase(choices[index].id);
  }
  if (id === "replay-play") playReplay();
  if (id === "replay-pause") stopReplay();
  if (id === "replay-reset") {
    stopReplay();
    state.step = 0;
    renderStep();
  }
  if (id === "download-case") downloadCase();
  if (id === "toy-find") {
    const input = findToyInput(
      Number($("toy-trigger").value),
      $("toy-equivalent").checked,
    );
    if (input === null) {
      renderToy();
      setText(
        "toy-explain",
        "No differing input exists in this bounded authored model because the candidate is unchanged.",
      );
    } else {
      $("toy-input").value = input;
      renderToy();
    }
  }
  if (id === "toy-reset") {
    $("toy-input").value = 0;
    $("toy-trigger").value = 17;
    $("toy-equivalent").checked = false;
    renderToy();
  }
});
document.addEventListener("change", (event) => {
  if (event.target.name === "policy") {
    stopReplay();
    state.policy = event.target.value;
    state.step = 0;
    setText("policy-description", descriptions[state.policy]);
    if (saved) renderCase();
  }
  if (
    event.target.id === "family-filter" ||
    event.target.id === "cohort-filter"
  ) {
    stopReplay();
    state.family = $("family-filter").value;
    state.cohort = $("cohort-filter").value;
    state.shown = 20;
    state.step = 0;
    renderQueue();
  }
  if (event.target.id === "random-seed") {
    stopReplay();
    state.seed = event.target.value;
    state.step = 0;
    renderCase();
  }
  if (event.target.id === "toy-equivalent") renderToy();
});
document.addEventListener("input", (event) => {
  if (event.target.id === "case-search") {
    stopReplay();
    state.query = event.target.value;
    state.shown = 20;
    state.step = 0;
    renderQueue();
  }
  if (event.target.id === "toy-input" || event.target.id === "toy-trigger")
    renderToy();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stopReplay();
});
document.addEventListener("ui-font-scale", syncTextSize);
document.addEventListener("ui-content-restored", restored);
const caseObserver = new IntersectionObserver(
  (entries) => {
    if (entries.some((entry) => entry.isIntersecting)) {
      loadCases();
      caseObserver.disconnect();
    }
  },
  { rootMargin: "100px" },
);
caseObserver.observe($("workbench"));
const diagnosticObserver = new IntersectionObserver(
  (entries) => {
    if (entries.some((entry) => entry.isIntersecting)) {
      loadDiagnostic();
      diagnosticObserver.disconnect();
    }
  },
  { rootMargin: "100px" },
);
diagnosticObserver.observe($("receipts"));
syncTextSize();
renderToy();
loadOverview();
