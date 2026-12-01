# Implementation walkthrough

## Follow one question through the code

Start with `app.py`: the UI creates a service container and submits the question, selected
mode and active repository to `Investigator.run`. `src/opslens/agent.py` builds the actual
LangGraph. Read `_route`, `_decide`, `_execute`, and `_generate` in that order.

For a retry investigation, the routing heuristic selects the troubleshooting skill. It
loads only that skill's instructions, then supplies its permitted tool schemas to the
local model. The model may search documents, search code, locate a function or inspect a
file. Each decision is based on the question and the accumulating observations. A trace
records the operations, not hidden reasoning. The sequence is not guaranteed and must be
evaluated on the selected local model.

At completion, `_generate` requests JSON claims. `validate_answer` verifies the referenced
IDs and copied quotes against the exact evidence supplied to that generation. Source
labels come from the catalog, not from model-written paths. Invalid claims are dropped;
an empty valid set becomes an insufficient-evidence response.

## Module map

| Module | Responsibility | Why it is separate |
|---|---|---|
| `config.py` | Typed YAML/env settings, local endpoint validation | One source of runtime policy |
| `types.py` | Chunk identity, answer schema and run result | Shared contracts |
| `documents.py` | PDF/DOCX/MD/TXT parsing and section chunks | Independent ingestion tests |
| `repository.py` | ZIP safety and Python AST analysis | No executable dependency on uploaded code |
| `web.py` | Exact-URL permissions, robots, pinned HTTPS, HTML extraction | Explicit optional internet boundary |
| `models.py` | Local Ollama transport, embeddings cache, model routing | No cloud SDK or paid inference path |
| `store.py` | Chroma, active revision catalog, BM25 and RRF | Shared UI/CLI search behavior |
| `tools.py` | Tool schemas, access checks, navigation and comparisons | Independently testable capabilities |
| `agent.py` | LangGraph state, conditional loop, context and answer checks | Orchestration is separate from tools |
| `service.py` | Constructs application services | Reused by UI, CLI and evaluation |
| `__main__.py` | CLI commands | Repeatable indexing and smoke checks |

## Context engineering

The trusted system instruction and selected skill are separate from retrieved evidence.
Only the last few operational observations are carried forward; raw model reasoning is
discarded. The generation stage receives a bounded evidence subset. Prior user questions
can clarify follow-ups, but previous generated answers are not treated as sources.

The budget is a conservative UTF-8 byte/character approximation, not exact model-token
accounting. Ollama's configured context and output caps provide another boundary. Very
long questions, non-Latin text or verbose tool schemas can still reduce usable context;
the local acceptance procedure includes context and truncation checks.

Nomic uses different prefixes for queries and documents. Long code excerpts are embedded
as bounded subspans and their vectors are mean-pooled and normalized. This avoids silently
discarding the tail of long code chunks, but can dilute retrieval precision. Smaller
AST chunks or a code-specific embedding model are future experiments, not claimed gains.

## Reliability choices

- The graph allows at most eight tool attempts by default and at most two per decision.
- Identical tool name/argument pairs are not executed repeatedly in one investigation.
- Pydantic rejects unexpected fields, invalid line ranges and unsupported filters.
- HTTP transport retries connection/protocol failure once; model read timeouts are not blindly retried.
- The run has a cooperative time budget, plus per-model-request and web deadlines.
  A currently executing parser or embedding operation is not forcibly killed at the
  overall deadline. Strict process-level cancellation is deferred.
- Tool and model failures become visible trace events. Empty evidence and invalid JSON
  produce explicit failure/insufficient-evidence responses, not fabricated successful answers.
- A fresh data directory is required when the embedding model changes.

## Three-day learning and verification plan

| Day | Work | Proof to produce |
|---|---|---|
| 1 | Install; run doctor; index two sample documents; use Standard RAG; read parser/store code | One real-model answer with a source quote checked manually |
| 2 | Select synthetic repo; inspect five skill files; run agentic retry question; index Bonobo | A real trace with at least two distinct tools and accurate file/line references |
| 3 | Run full real evaluation; compare models if memory permits; rehearse manager demo | Saved evaluation results and a list of known limitations |

For learning, first predict the tool sequence and relevant function before running the
question. Then compare your prediction with the trace. Change a synthetic default, upload
the ZIP again under the same label, and check that the answer uses the revised source.
Do not change several retrieval/model settings at once; otherwise you cannot attribute
differences in quality or latency.

## Implemented versus deferred

Implemented: all five skills; eleven tools including optional constrained web retrieval;
dynamic tool loop; document and code retrieval; deterministic model routing; incremental
indexing; source/quote checks; tests and evaluation runner; Windows setup; local privacy
controls. These implementation claims do not imply real-model quality has been validated.

Deferred: OCR, JavaScript rendering, web crawling, generated synthetic knowledge layers,
complete call-graph resolution, learned reranking, MCP integration, distributed indexing,
multi-user access control, durable chat history, chat export, remote model serving and
production governance. Exact-token context fitting and process-isolated parsing are
also future hardening work.
