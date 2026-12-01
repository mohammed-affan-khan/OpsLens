# Reference architecture review

Reviewed the supplied 18-page photographed architecture walkthrough. The review covers
the visible material across all pages, not the underlying private codebase. Some original
screenshots contain clipped text. No private source, PDF pages or screenshots are bundled
in the public project.

| Pages | Visible concepts | OpsLens decision |
|---|---|---|
| 1–4 | Indexing/UI entry points, request handling, RAG-versus-agent dispatch, tools, fallback and citations | Retain UI/CLI separation and visible execution modes; use an explicit LangGraph loop |
| 5–8 | Retrieval/reranking layers, embeddings, vector metadata, caches, prompts, configuration and logging | Retain modular retrieval, content-keyed cache, typed config and traces; replace external inference |
| 9–10 | Shared UI/CLI backend, session/auth concepts, repository discovery and file readers | Share one service layer; use safe ZIP snapshots; defer multi-user authentication |
| 11–12 | Regex code chunks, AST analysis for derived knowledge, line metadata, proposed document chunk sizing | Use AST boundaries directly for Python; preserve page/heading metadata for documents |
| 13–14 | Embedding model compatibility, hash manifests, vector scoring, query expansion, candidate reranking | Enforce model-tag compatibility, staged revisions and RRF; avoid arbitrary score-as-confidence claims |
| 15–16 | Diversity, generated module/system summaries, cross-repository narratives, prompt grounding | Keep source diversity; defer generated knowledge to avoid mixing generated claims with primary evidence |
| 17–18 | Insufficient-evidence behavior, document-only adaptation, loader and citation changes | Retain explicit abstention; implement document-specific tools and application-generated citations |

## Retain

Evidence-first answers, reusable retrieval tools, separate ingestion and answering,
embedding caches, incremental updates, operational traces, source metadata and context
budgets. These are useful regardless of UI or orchestration library.

## Simplify

One Streamlit application, one Ollama endpoint, embedded Chroma and SQLite, and one agent.
No custom external inference/authentication adapter, separate log-analysis product,
multiple fallback providers, query cache or large generated-knowledge hierarchy.

## Improve

Direct AST code chunks rather than regex-only function boundaries; validated tool schemas;
safe virtual ZIP extraction; explicit evidence IDs and quote checks; real BM25/RRF;
namespace/repository isolation; cooperative run limits; exact-URL live retrieval; and
test results that distinguish framework execution from model performance.

## Defer

Synthetic architecture narratives, cross-repository whole-system graphs, large rerankers,
query-expansion ensembles, LDAP/session infrastructure, model-generated configuration
artifacts and production execution tools. Add them only after local model quality and
the core retrieval workflow have passed a meaningful acceptance evaluation.
