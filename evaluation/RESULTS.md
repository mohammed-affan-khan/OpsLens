# Actual verification results

Build date: **9 November 2026**. Test environment: Python 3.12.14 on Linux.

| Check | Actual result | What this establishes |
|---|---|---|
| Automated suite | **57 passed**, 0 failures, 0 errors; 22.34 seconds | Tested application contracts and regression cases |
| Ruff | Passed | Selected correctness/import rules |
| Bytecode compilation | Passed | Python syntax/import compilation, not runtime behavior |
| `pip check` | Passed | Installed Linux package requirements are internally consistent |
| Windows dependency resolution | 123 packages resolved for CPython 3.12 Windows x86_64 | Compatible dependency resolution and binary artifacts; Windows execution is unverified |
| Public repository | 217 eligible files, 1439 chunks, 1005 definitions, zero Python parse errors | Actual Bonobo static parsing at the recorded commit |
| Streamlit | Automated app boot and empty-workspace chat path passed | The UI executes under Streamlit's AppTest, not a full real-model browser session |
| Real Ollama inference | **Not run** | No inference quality or speed claim |
| Real semantic embeddings | **Not run** | Hash embeddings were substituted only in test/evaluation fixtures |
| Live Teradata page ingestion | **Not verified** | Network extraction controls tested with fixtures; permitted local upload is the documented fallback |

The JUnit file, machine-readable verification, public-repository report and fixture
results are included beside this document. No hosted LLM evaluation service was used.

## Tests that distinguish RAG and agent operation

The actual compiled LangGraph is exercised with a controlled model double. One test
chooses document search, adapts its next action after inspecting results, searches the
repository, reads the discovered path, and finishes with evidence from both namespaces.
Another verifies Standard RAG executes exactly one document retrieval. These establish
real graph/tool execution, not real-model autonomous decision quality.

Other tests cover PDF page metadata, DOCX tables/headings, Markdown chunks, incremental
revisions, failed-update recovery, deleted repository files, namespace filtering, all
mandatory tool contracts, path/line restrictions, model routing, context limits and
source-type balance, malformed citations, exact-quote mismatch, ZIP traversal/symlinks/
collisions/size limits, secret/binary exclusion, no source execution, DNS/private-address
rejection, robots directives, local-only inference configuration, transport payloads,
embedding caching and telemetry-safe operational logs.

The prompt-injection test deliberately requests an unauthorized shell tool after
retrieving malicious document text. The capability gate rejects it. This does not
prove that a real model will always ignore malicious instructions or interpret evidence correctly.

## Fixture evaluation — not an LLM benchmark

- Cases: **20**; 16 contribute expected evidence targets to source recall.
- Mean source Recall@6 per namespace: **0.96875**.
- Deterministic routing accuracy on this small set: **1.00**.
- Case T02 recovered one of its two expected evidence targets. This is a recorded retrieval gap.
- Citation entailment accuracy, real-model groundedness and task completion: **not measured**.
- Fixture timings are local retrieval timings with hashed test vectors, not real inference latency.

Cross-source cases pool up to six results per namespace. These are source/section targets,
not a universal chunk-recall benchmark. The synthetic corpus and questions are small and
purpose-built; do not put this score on a resume as a production accuracy metric.

## Required laptop verification

Run the README setup, `doctor`, and `demo`; test a real Standard RAG answer and a multi-tool
cross-source investigation. Verify file/line references against source. Run
`evaluation/run.py --real --limit 3`, then the full set if successful. Record hardware,
model tags/digests, Ollama version and context settings; manually score groundedness,
citation entailment and task completion. Test offline operation after initial downloads.
