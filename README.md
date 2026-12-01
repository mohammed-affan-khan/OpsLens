# OpsLens

**A local technical knowledge, troubleshooting and code investigation assistant.**

OpsLens combines document RAG with a single LangGraph agent that chooses read-only tools,
inspects their results, and decides what to retrieve next. Streamlit displays answers,
source evidence, model selection and operational traces. No paid inference API, API key,
cloud account, Docker or GPU is required by the application.

**Verification boundary:** automated tests exercise actual LangGraph, Chroma and Streamlit
with deterministic model/embedding doubles. Real Ollama inference and Windows execution
must be verified locally. See [the actual results](evaluation/RESULTS.md). This is a local
engineering MVP, not a production deployment or a promise of hallucination-free answers.

## Windows quick start

Use **64-bit Python 3.12** and Windows 10/11. Install Python from
[python.org](https://www.python.org/downloads/windows/) and Ollama from
[ollama.com/download/windows](https://ollama.com/download/windows). Extract this ZIP into a
short path, for example `C:\Projects\opslens`. Open PowerShell in that directory.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.lock.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
```

No activation is necessary. `requirements-windows.lock.txt` pins the resolved Windows
Python 3.12 dependency set, including test tools. On Linux/macOS use
`python -m pip install -r requirements-dev.txt` and `python -m pip install --no-deps -e .`
inside your virtual environment.

Download the two default local models once:

```powershell
ollama pull qwen3:4b
ollama pull nomic-embed-text:v1.5
ollama list
```

For strict local-only operation, **quit the Ollama tray application first**, then run
the following in a separate PowerShell window and leave it running:

```powershell
$env:OLLAMA_NO_CLOUD = "1"
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:OLLAMA_MAX_LOADED_MODELS = "1"
$env:OLLAMA_NUM_PARALLEL = "1"
ollama serve
```

Alternatively configure these variables for the Windows user and restart Ollama.
Setting them only in the Streamlit shell does **not** reconfigure an already-running
Ollama server. Do not run a second server if the tray application already owns port 11434.

Back in the project PowerShell window:

```powershell
.\.venv\Scripts\python.exe -m opslens doctor
.\.venv\Scripts\python.exe -m opslens demo
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501). Select repository **synthetic-etl**.
Ask “Investigate retry exhaustion using documentation and source code.” Use **Agentic AI**.
Expand **Agent execution**, **Documentation evidence** and **Code evidence**.
Initial indexing and model warm-up may be slow on a CPU; no laptop latency benchmark is claimed.

## Three ways to add knowledge

1. Upload PDF, DOCX, Markdown or UTF-8 TXT. The same filename updates that document.
   Give different versions distinct filenames if both must remain searchable.
   PDF requires a text layer; scanned PDFs need OCR before upload.
2. Add one permitted public documentation URL. Enable public pages, check its terms,
   and use the explicit URL-ingestion button. The loader obeys robots/access restrictions
   and fails closed on redirects, missing robots rules or unusable JavaScript shells.
   [Teradata setup](docs/teradata_setup.md) includes source links and a PDF fallback.
3. Upload an authorized repository ZIP with a label. The same label updates its snapshot
   and removes deleted files from its index. Select that label before asking code questions.
   The supplied [Bonobo ZIP](sample_data/bonobo-public.zip) is a real public ETL repository.
   Its commit, checksum and license are recorded in `sample_data/public_repo.json`.

## Run the public repository demonstration

```powershell
.\.venv\Scripts\python.exe -m opslens ingest-repo sample_data\bonobo-public.zip --name bonobo
.\.venv\Scripts\python.exe -m opslens ask "Explain how NodeExecutionContext.step handles failures." --repo bonobo --mode "Agentic AI"
```

Bonobo is used only as static input: do not install its dependencies to use OpsLens.
It is an older Python ETL project, selected for inspectable source structure rather than
as a recommendation for new production ETL. No Bonobo–Teradata integration is asserted.

## Hardware profiles

| RAM | Chat / investigation model | Embeddings | Practical guidance |
|---|---|---|---|
| 8 GB | `qwen3:1.7b` for both | `nomic-embed-text:v1.5` | Small documents/repos; close other apps. Tool and answer quality may be weaker. Start with RAG. |
| 16 GB | `qwen3:4b` for both, default | Same | Conservative CPU starting point. Try 8B only after monitoring available memory. |
| 32 GB | 4B for RAG; `qwen3:8b` for investigations | Same | 14B optional for slower, larger investigations; measure on your hardware. |

Model download sizes are about 1.4/2.5/5.2/9.3 GB for 1.7B/4B/8B/14B Q4_K_M;
runtime RAM also includes context/KV cache, embeddings, Chroma, Python and Windows.
These are planning recommendations, not measured minimum RAM guarantees.

Change model tags in the UI or `config/settings.yaml`. For 8 GB, for example:

```powershell
ollama pull qwen3:1.7b
$env:OPSLENS_MODEL = "qwen3:1.7b"
$env:OPSLENS_STRONG_MODEL = "qwen3:1.7b"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Keep the default 8K context initially; reduce evidence size before changing model context.
No model weights are bundled. Record `ollama --version` and `ollama list` when evaluating;
tags can change upstream. Changing embedding model **or its underlying weights** requires
a new data directory and reindexing. Model-tag mismatch is blocked automatically;
changed weights under the same tag are not detected automatically.

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe evaluation\run.py --output evaluation\local_results_fixture.json
# Real local models, first three cases; inspect answers and evidence manually:
.\.venv\Scripts\python.exe evaluation\run.py --real --limit 3 --output evaluation\local_results_real.json
# Full 20-question evaluation:
.\.venv\Scripts\python.exe evaluation\run.py --real --output evaluation\local_results_real_full.json
```

Fixture scores are not real model benchmarks. Groundedness, citation entailment and
task completion remain manual review fields. See [evaluation instructions](evaluation/README.md).

## What is included

| Area | Implementation |
|---|---|
| RAG | Local Ollama embeddings, persistent Chroma collections, BM25, RRF, relevance gate and source diversity |
| Agent | Actual LangGraph conditional loop, dynamic Ollama tool selection, bounded execution, five progressively loaded skills |
| Code | ZIP validation, safe in-memory extraction into a local snapshot, AST definitions/imports/call candidates, exact line references |
| Evidence | Immutable chunk IDs, document/page/version metadata, quote matching and application-generated source references |
| Operations | YAML/env configuration, local model routing, structured JSONL metrics, CLI and Streamlit |
| Safety | Local inference addresses only, no uploaded-code execution, no shell tool, restricted optional web access |

## Guide map

- [Architecture and Mermaid diagrams](docs/architecture.md)
- [Implementation walkthrough and three-day learning plan](docs/implementation.md)
- [Five-minute manager demo](docs/demo_guide.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Security limitations and AFW procedure](docs/security_and_afw.md)
- [Resume bullets and 15 interview answers](docs/interview.md)
- [Reference PDF decisions](docs/reference_review.md)
- [Research and technology decisions](docs/research.md)

MIT license for OpsLens code. Third-party source retains its original license; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). No AFW source, proprietary documentation,
model weights, environment directories or generated indexes belong in a public repository.
#   O p s L e n s  
 