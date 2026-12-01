# Resume and interview preparation

Use these bullets after completing the local real-model acceptance checks. Describe
the project as a personal engineering project; do not imply production deployment or
company adoption. Do not add fixture scores as business impact metrics.

## Three resume bullets

- Built OpsLens, a local Python/Streamlit technical assistant combining Ollama inference,
  Chroma vector search, BM25 and Reciprocal Rank Fusion with source-grounded document answers.
- Implemented a LangGraph investigation loop with five reusable agent skills, validated
  read-only tools, bounded context and execution, model routing and structured operational traces.
- Developed safe repository ZIP ingestion and Python AST navigation with file/line citations,
  incremental indexing, cross-source investigation support and automated security/workflow tests.

## One-minute architecture explanation

“OpsLens helps engineers answer questions that require both documentation and source code.
It parses uploaded documents and authorized repository ZIPs, preserves source locations,
creates local embeddings, and stores chunks in Chroma. BM25 complements vector search for
exact identifiers; Reciprocal Rank Fusion combines their rankings. Straightforward document
questions use one retrieval. For investigation, LangGraph runs one agent that selects a
skill and dynamically chooses read-only tools until it has evidence or reaches its budget.
Ollama generates structured claims, and application code checks evidence IDs and quoted
support before rendering citations. The UI exposes tools and evidence rather than hidden
reasoning. It is a local MVP: static relationships are approximate, and quote validation
does not eliminate the need to review model interpretation.”

## Fifteen likely questions

1. **Why use RAG instead of simply asking an LLM?**
   The needed facts live in versioned documents and code the model may never have seen.
   Retrieval supplies current, reviewable evidence without retraining.

2. **What does an embedding represent?**
   It maps text into a numeric vector so related text can be nearby under a distance
   function. The coordinates do not themselves constitute factual evidence; the original
   chunk remains the source.

3. **Why combine semantic retrieval and BM25?**
   Vectors help with paraphrases. BM25 helps with exact error names, parameters and symbols.
   RRF combines ranks without pretending their raw scores are directly comparable.

4. **How does RRF work?**
   Each result receives `1/(60+rank)` from each ranked list; the sums determine order.
   The constant dampens rank differences. The resulting score is not a calibrated confidence.

5. **What makes the agent genuine rather than a fixed pipeline?**
   The model chooses the next tool and arguments after receiving observations. LangGraph
   controls the legal loop and termination. The separate Standard RAG path deliberately
   remains fixed. The scripted test verifies orchestration; local acceptance tests assess autonomy.

6. **How do a skill and a tool differ?**
   A skill describes an approach and permitted capabilities. A tool is an executable,
   schema-validated operation. For example, troubleshooting guidance can choose between
   document search, code search and function reading.

7. **How does dynamic function calling work?**
   Ollama receives JSON tool schemas and returns function names and arguments. The harness
   validates them against a local allowlist, executes the corresponding Python function,
   and sends bounded observations into the next decision.

8. **Why LangGraph?**
   Explicit state and conditional transitions make the loop, limits and failure paths
   inspectable and testable. A smaller fixed RAG task would not need a full agent loop.

9. **Why route models?**
   A smaller model may use fewer local resources for simple answers; a larger one may be
   more capable at investigations. This is a latency/resource trade-off, not API cost savings.
   Both routes can use the same model.

10. **How do you avoid fabricated citations?**
    Source IDs are generated during ingestion. The model must reference a supplied ID and
    copy supporting text. The renderer derives filenames/pages/lines from metadata. This
    detects nonexistent citations but cannot fully prove semantic entailment.

11. **How is prompt injection handled?**
    Retrieved content is untrusted, skills come only from the application, and the agent
    has no shell or general internet tool. Inputs are validated. These reduce impact;
    they do not guarantee that a model cannot be misled.

12. **What can the repository analyzer infer?**
    It identifies Python definitions, signatures, docstrings, imports and syntactic call
    targets, with exact locations. Calls involving dynamic dispatch or aliases remain
    candidates. Other supported formats receive text indexing rather than semantic parsing.

13. **How are incremental updates kept consistent?**
    New content is embedded and staged first. A SQLite transaction publishes active chunk
    IDs and the updated repository snapshot. Only then are old vectors removed. An embedding
    failure leaves the old active revision searchable.

14. **How did you evaluate it?**
    Automated tests cover parsing, storage, actual graph transitions, tool contracts,
    malicious archives, citation rejection and UI startup using controlled doubles. A
    20-question dataset supports optional real Ollama evaluation. Report real results only
    after running it; manually assess entailment and task completion.

15. **What would change at production scale?**
    Add authentication/ACL-aware retrieval, isolated ingestion workers, scalable search,
    managed approved model serving, audited storage, observability, governance and repeated
    evaluation. BM25 reconstruction per query and a single local process would be replaced.
