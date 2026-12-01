# Architecture

OpsLens runs as one local Python application and one local Ollama runtime. Chroma and
SQLite persist under the configured data directory; neither requires a server process.
There is one investigating agent, not a team of agents.

```mermaid
flowchart TD
    UI["Streamlit and CLI"] --> D["Document parsers"]
    UI --> Z["Validated ZIP snapshot"]
    UI --> A["LangGraph investigator"]
    W["Approved public pages"] --> D
    Z --> P["AST and text chunks"]
    D --> E["Local embeddings and cache"]
    P --> E
    E --> K["Chroma and SQLite catalog"]
    K --> R["BM25 and vector search"]
    R --> F["RRF and source diversity"]
    A --> T["Validated read-only tools"]
    T --> F
    T --> Z
    T --> W
    T --> A
    A --> L["Local Ollama"]
    L --> A
    A --> C["Quote and citation validation"]
    C --> UI
```

## Agent graph

```mermaid
flowchart TD
    Q["User question"] --> R["Intent, skill and model routing"]
    R -->|Standard RAG| S["One document retrieval"]
    R -->|Agentic AI| M["Model chooses tools or stops"]
    M -->|Valid calls within budget| T["Validate and execute tools"]
    T --> O["Accumulate evidence and observations"]
    O --> M
    M -->|Enough evidence or budget reached| G["Generate structured claims"]
    S --> G
    G --> V["Validate IDs and exact quotes"]
    V --> A["Answer, evidence and trace"]
```

The routing heuristic chooses a skill and model; it does not predetermine the agent's
tool sequence. At each `decide` node Ollama receives tool schemas, the selected skill,
the question and bounded observations. Its structured tool requests are validated and
executed. Subsequent decisions see actual outputs. A scripted test verifies adaptive
multi-step execution; real model decision quality must be measured separately.

Standard RAG always searches documents once and generates an answer. It does not claim
autonomy. If an agent retrieves nothing, OpsLens reports insufficient evidence instead
of disguising an automatic fixed search sequence as a successful investigation.

## Evidence and storage

| Store | Purpose | Persistence |
|---|---|---|
| Chroma `documents` | Document text, vectors and source metadata | Local disk |
| Chroma `repository` | Code/configuration chunks and repository metadata | Local disk |
| SQLite catalog | Active source revisions and safe repository snapshots | Local disk |
| SQLite embedding cache | Model-tag and content-keyed vectors | Local disk |
| Session evidence ledger | Exact excerpts available for this answer | Memory |
| `runs.jsonl` | Tool names/status/counts/timings and reported usage | Local disk |

Source changes stage new chunks before publishing their active IDs in one SQLite
transaction. A failed embedding stage preserves the preceding active revision. Repository
updates commit snapshot and active source IDs together, then remove obsolete vectors.
This avoids exposing half-updated repositories. A crash after publication can leave
unreferenced vectors; `cleanup()` removes them at the next successful ingestion.

Duplicate reuploads of the same source do no embedding work. Equal text in distinct
sources retains both attributions; the embedding cache reuses applicable vectors. Query
deduplication is source-aware. The catalog uses filenames as uploaded document identity,
canonical URL for web documents, and repository label plus path for code identity.

## Hybrid retrieval

1. Query embeddings search Chroma using cosine distance and metadata filters.
2. BM25 searches text, heading and filename tokens; underscores/camel case become searchable terms.
3. Reciprocal Rank Fusion adds `1 / (60 + rank)` for each ranked list.
4. A coarse semantic-distance gate removes weak semantic-only candidates. RRF scores are not probabilities.
5. Exact repeated content within a source is removed; at most three chunks per source survive.
6. A byte/character budget bounds the evidence sent to generation.

BM25 is reconstructed from active Chroma content per query. This is simple and consistent
for laptop-sized collections, but becomes expensive at scale. A learned reranker is deferred.

## Skills, tools and trust

Five versioned `skills/*/SKILL.md` files contain investigation instructions and tool
allowlists. Only one skill body is loaded per run. They are application assets, not
automatically installed ChatGPT skills. Uploaded repositories' own SKILL.md files never
become trusted instructions.

Tools are concrete Python operations with Pydantic input contracts. Skills guide tool
choice; LangGraph controls iteration and state. The model cannot introduce executable
Python, arbitrary filesystem access, browser automation or shell commands.

Code navigation reads a validated SQLite snapshot. It does not walk user-selected disk
paths after upload. This eliminates filesystem symlink races for repository read tools.
Imports and calls are AST-derived candidates; alias resolution, polymorphism, reflection,
SQL dependency resolution and complete runtime call graphs are not implemented.

## Answer validation and its limit

The model emits separate claims with evidence IDs and supporting quotes. Unknown IDs and
quotes absent from the supplied excerpt are rejected. The application generates all source
locations from stored metadata. Hypotheses are labeled. A valid quote does not prove that
the paraphrased claim logically follows from it: semantic entailment and real-model
prompt-injection resistance require evaluation and human review. No confidence percentage
is manufactured.
