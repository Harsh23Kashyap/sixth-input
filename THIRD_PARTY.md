# Third-party material

The 17 reference Dafny bodies in `benchmarks/reference/` come unchanged from [Stanford Centaur's Clover](https://github.com/stanford-centaur/Clover) at `c91cc17ceb7115eca9fdd1db068e7a925010ed64`. The extracted five-input arguments and source-dependent adaptations are also derived from that MIT release. Copyright (c) 2023 Livia Sun. The full notice is retained in [sources/Clover-MIT.txt](sources/Clover-MIT.txt). Our license does not replace that notice.

The diagnostic isolates the unchanged `extract_exe_result` function from the same pinned MIT source at runtime, only when the local source is present. It does not import the paid model pipeline. No full paper text, paid-model outputs or MBPP examples are redistributed.

cvc5 1.4.2 and NumPy 2.4.6 are installed dependencies, with their own license terms. cvc5's main code uses modified BSD terms and includes separately licensed dependencies. NumPy's installed metadata declares BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0. We publish dependency pins and metadata/license hashes, not their binaries. Official Dafny 4.11.0 is a separately acquired local tool; its compiler, runtime build products and archive are not committed.

The selected paper is [Clover: Closed-Loop Verifiable Code Generation](https://arxiv.org/abs/2310.17807v4). Its arXiv non-exclusive distribution license does not authorize us to republish the PDF or extracted text. Figures on the application will be independently authored from measured numerical results.
