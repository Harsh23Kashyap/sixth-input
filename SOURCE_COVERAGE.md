# Reading and source scope

The full selected Clover paper, arXiv:2310.17807v4, was read through the end of all 59 pages (3,052 extracted layout lines), including the proofs, prompts, reconstruction details and appendices. This is a text reading claim; every figure has not been visually inspected. The paper's PDF and extracted text stay local. Its non-exclusive arXiv distribution license is not a license to republish the paper here.

The official Stanford Centaur release is pinned to `c91cc17ceb7115eca9fdd1db068e7a925010ed64`. The complete non-truncated Git tree was inventoried:2,687entries,2,224file blobs. Eight selected implementation/license files were read through EOF:

| Path | Lines | Scope |
| --- | ---: | --- |
| LICENSE |21| MIT notice and conditions |
| README.md |47| Setup, dataset and model dependencies |
| clover/README.md |21| Component commands |
| clover/clover.py |388| All six-check orchestration and reconstruction |
| clover/equiv_tests.py |88| Code/doc/spec equivalence components |
| clover/exps.py |98| Collection and experiment paths |
| clover/sys_prompts.py |90| All released system prompt text, treated as source data |
| clover/utils.py |374| Source parsing, compiler and execution wrappers |

All17selected strong methods and their 17 released test drivers were read through EOF. They have one/two concrete integer/natural inputs and scalar integer/natural/Boolean outputs. The `cal_ans` body was also read and excluded because it has no input to probe. The remaining files were screened by their signatures; their bodies are not claimed fully read. The complete 62-file inclusion/exclusion ledger is [subset-coverage.json](sources/subset-coverage.json). All 248 acquired source/spec/test/template files were checked against the pinned Git blob hashes, but acquisition is distinct from reading.

The selected subset has 12 semantic families, because the three swap and four triple methods are related implementations. Strong source text is retained verbatim in `benchmarks/reference/`, with the original MIT notice in [Clover-MIT.txt](sources/Clover-MIT.txt). Driver call arguments are extracted explicitly. The driver for `triple` embeds the equivalent `triple4` body; the study uses the selected strong source rather than silently substituting that driver body.

Material source boundaries:

- Clover already compares preconditions and compares postconditions under both preconditions. Adding that condition is not an advancement in this study.
- The source collector names `dataset/Dafny`, while this tree stores `dataset/CloverBench`; our path adapter is disclosed.
- The lab tree has 62 strong programs, while the paper reports 60. Our 17-program selection is defined from the release, not presented as all 60.
- The code-equivalence parser can compare the same `Uncompiled` failure sentinel. This is a component observation; it does not establish acceptance by all six checks.
- The paid GPT-4/sglang reconstruction pipeline is not run. No API key is needed for the native component study.
- MBPP is outside our scope; the repository's MIT notice is not used to settle third-party MBPP rights.

Official Dafny 4.11.0 arm64/macOS was downloaded from the recognized Dafny GitHub release and verified against its published SHA256. Its Python-target help was consulted for translation flags. An independently authored AddOne program, then an authored multi-output/Boolean program, established translation and native invocation feasibility. Python-backend identifiers double underscores; the explicit worker adapter records both Dafny and compiled names. Neither fixture is a Clover result. Dafny's version differs from the paper's 4.0.0.50303 / Z3 4.8.12 toolchain.

cvc5's installed 144-line COPYING was read through EOF: modified BSD terms with separate dependency notices and optional GPL build caveats. We redistribute no solver/compiler binary. Exact versions, package metadata/license hashes and options are in [environment.json](sources/environment.json). Local acquisition receipts preserve downloaded archive/tool hashes; public source URLs and selected hashes are in [acquisition.json](sources/acquisition.json).

Current faculty contact was checked on [Clark Barrett's official Stanford page](https://theory.stanford.edu/~barrett/): `barrettc@stanford.edu`. The paper's older address is not assumed current. The page does not establish project availability or permission to bypass admissions. No outreach was sent.
