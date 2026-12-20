# The sixth input

An execution-equivalence workbench inspired by [Clover](https://arxiv.org/abs/2310.17807v4). It keeps the five supplied tests, adds a bounded search for another input, and shows the outputs and receipts that actually ran.

[Open the application](https://harsh23kashyap.github.io/sixth-input/) · [Findings](FINDINGS.md) · [Frozen protocol](PROTOCOL.md) · [Validation](VALIDATION.md) · [Application QA](QUALITY.md)

On 68 authored rare-input changes to 17 released scalar programs, the frozen cvc5 search found every difference. Its equal-family catch rate improved by 13.89 percentage points over the strongest fixed primary control, with a paired 12-family interval of [4.17, 18.75] points. It met the prespecified 10-point target; none of 34 constructed equivalent cases was rejected.

The candidates are deliberately narrow guarded output changes, visible to every model-aware control. Their guards avoid all five original inputs by construction. This is a bounded component study, not a natural distribution of model mistakes, an automatic frontend for arbitrary Dafny, or a full reproduction of Clover's six-check pipeline. The paper already discusses stronger code-equivalence testing; this project implements and evaluates that direction rather than claiming to invent it.

The separate CLI diagnostic remains **partial/unresolved**: the first positive-source invocation timed out at the frozen 12-second limit, while the second succeeded. Its original strict checker fails and is preserved. The post-exposure recount does not replace that criterion or rerun the fixture. See [the amendment](AMENDMENTS.md).

## What is here

- The pinned MIT reference bodies and original call arguments, with twelve semantic families keeping swap/triple aliases together.
- Six primary policies, including code-aware boundaries, model-aware enumeration and random search under the same extra-native-input budget; two fixed random-seed sensitivities remain separate.
- Actual Dafny 4.11 Python-backend execution: 2,699 unique method calls and 102 prespecified wrong-case witnesses, checked against independent scalar implementations.
- An independent recount of 1,088 policy plans and all 1,000 paired bootstrap draws.
- A static workbench with saved input/output replay, visible guards, source inspection, finite input-domain maps, a separate live authored JavaScript exercise, and recorded receipt faults.

Built by Harsh Kashyap. Independent work; no affiliation or endorsement by the paper's authors.

## Audit the saved evidence

A normal clone retains the prospective Git objects. A shallow clone needs the earlier history before the freeze check can verify those objects.


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/check_freeze_files.py
.venv/bin/python src/validate_results.py
.venv/bin/python scripts/check_diagnostic_observations.py
node tests/check_site.mjs
```

The main independent checker imports none of the production search/native/oracle functions. It checks the saved source hashes, request identities, types, mathematical outputs, search receipts, budgets, family denominators, all bootstrap draws and the primary decision. It does not pretend to regenerate wall-clock-limited choices on another machine. The additive diagnostic checker reports recorded observations as consistent while retaining the experiment's partial status.

The immutable scientific input commit is `6ca82fc09467abca8aa7a6fccfe0334086787c3b`; the prospective manifest commit is `f59a1a6ab4798657166225681d789eb96307d7ff`. All 42 paths in [FREEZE_INPUTS.txt](FREEZE_INPUTS.txt) remain unchanged. The runner checks the committed files, environment and compiler before its first source-case search, and refuses existing results.

To repeat the native experiment, use a fresh worktree at the prospective manifest commit, where no results exist. Install Python 3.11.14 and the pinned requirements, then acquire/extract the official arm64/macOS Dafny 4.11.0 release with executable permissions preserved. The exact recognized-source URL and SHA256 are in [sources/environment.json](sources/environment.json). Pass the extracted compiler path to `src/study.py --dafny`. Other platforms are not silently substituted for that frozen local environment.

The separate source-exact parser diagnostic also needs `clover/equiv_tests.py` from the pinned MIT release under `sources/local/clover/`. It verifies the full-file SHA256 before isolating the pure parser. Its original process pair already has an unresolved positive control; a fresh run must be treated as a new experiment rather than overwriting these observations.

## Run the application locally

```sh
.venv/bin/python scripts/build_site_data.py
.venv/bin/python scripts/build_page.py
python3 -m http.server 8840 --directory website
```

Open `http://127.0.0.1:8840/`. The application serves static evidence; it does not call a model provider or compile a visitor's code. The authored exercise runs only its declared JavaScript model. The large case payload loads when the workbench is reached. Build-only templates, private QA and local sources are excluded from the Pages runtime artifact.

`scripts/plot_results.py` exports the standalone figures from saved statistics with Matplotlib 3.11.0. It does not refit a policy or run a new native comparison. CI recounts saved evidence and browser-model logic; it does not repeat the original native study. The local compiler fixture is explicitly skipped when the pinned compiler is absent, rather than described as a new native CI pass.

## Source and publication boundary

The full 59-page paper, eight core release files and all 34 selected source/test files were read through EOF; other release bodies are not claimed fully read. The 62-file selection ledger, version/path mismatches, licensing and omitted experiment legs are documented in [SOURCE_COVERAGE.md](SOURCE_COVERAGE.md).

Seventeen unchanged MIT source bodies are retained with the original [Clover notice](sources/Clover-MIT.txt). Our code and authored transformations use the root MIT license. Chivo and IBM Plex Mono remain under their own OFL notices in `website/fonts/`; IBM's reserved name is preserved. The paper PDF/text, upstream archive, compiler, generated runtime files, local raw acquisition cache, private screenshots, outreach, resume and credentials are excluded. See [THIRD_PARTY.md](THIRD_PARTY.md) and [WEBSITE_NOTICES.md](WEBSITE_NOTICES.md).
