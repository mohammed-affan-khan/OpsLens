# Troubleshooting

| Symptom | Check / action |
|---|---|
| Python not found | Install 64-bit Python 3.12; reopen PowerShell; run `py -0p` |
| PowerShell activation blocked | Use `.\.venv\Scripts\python.exe` directly; activation is unnecessary |
| Package cannot import | Run install commands from the extracted project root, including `pip install --no-deps -e .` |
| Unsupported Python/wheels | Use 64-bit CPython 3.12 and the Windows lockfile; ARM/native Windows execution was not tested |
| Ollama connection refused | Start Ollama; check port 11434 and run `python -m opslens doctor` |
| Port 11434 already in use | Quit the tray process before a separate `ollama serve`, or use the running tray instance |
| Model missing | Run the exact `ollama pull` commands; `doctor` compares exact tags |
| JSON/tool errors | Use the recommended Qwen3 tags and current compatible Ollama; check `runs.jsonl` for event types |
| Slow CPU answer | Warm the model, reduce corpus/context, use 4B or 1.7B, and pre-run demo questions; no fixed latency is promised |
| Out of memory | Close applications; set Ollama max loaded models/parallelism to 1 before restarting; use a smaller model |
| Time budget reached | Narrow the question; reduce requested breadth; adjust model/run timeouts only after measuring |
| “Embedding model changed” | Use a new `OPSLENS_DATA_DIR`, then reindex; do not mix embedding spaces |
| No PDF text | OCR the permitted document outside OpsLens, then upload a text-layer PDF |
| Poor PDF table extraction | Inspect evidence; provide a cleaned authorized Markdown/DOCX extract if necessary |
| URL fetch refused | Verify exact domain, permission, canonical no-query URL and robots policy; use a permitted local download |
| Website requires JavaScript/login | The MVP does not automate login or render JavaScript; use authorized local documents |
| No code results | Select the correct repository, check skipped files and supported extensions, then ask for a known symbol |
| Missing configuration file | Secret-pattern filters may have excluded it; sanitize a copy through the approved process, never weaken controls blindly |
| Wrong document version | Use distinct filenames for coexisting versions; set version metadata and include the version in the question |
| Empty answer despite hits | The model could not produce valid supported claims; inspect evidence, refine the question, or test a stronger model |
| One tool call in agent mode | The model may have stopped early or found enough evidence; a multi-step investigation is not guaranteed |
| Proposed setting described as implemented | Mark it as a failed evaluation case; inspect both sources and improve skill/prompt/retrieval before presenting |

## Local acceptance checklist

Run `doctor`, then `demo`. In Standard RAG ask a fact present in the synthetic operations
manual. In Agentic AI investigate retry exhaustion and confirm the trace includes both
documentation and code tools. Locate `run_job` and verify the shown line range. Change a
synthetic source and reupload using the same label to confirm fresh evidence. Index Bonobo
and locate `NodeExecutionContext.step`.

Run at least three `--real` evaluation cases. Record actual model tags/digests, Ollama
version, operating system, RAM, CPU/GPU, context size and elapsed times. Inspect model
server logs if you suspect context truncation. Run once with internet disconnected after
all models/dependencies are installed to verify the intended offline workflow.

The automated suite does not substitute for those acceptance checks. Do not present
fixture-only results as model accuracy, real inference latency or production reliability.
