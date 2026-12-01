# Technology decisions and primary sources

Research and dependency resolution date: **9 November 2026**. Exact direct versions are
in `requirements.txt`; the Windows lockfile resolves the full Python 3.12 Windows set.
The Linux package snapshot records the environment used for tests. Dependency resolution
is not the same as actual Windows execution or a security audit.

| Decision | Reason | Primary reference |
|---|---|---|
| LangGraph `StateGraph` | Explicit typed state and conditional transitions without an unnecessary multi-agent framework | [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api), [Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents) |
| Direct Ollama HTTP | Simple local `/api/chat` and `/api/embed`; avoids additional model wrappers | [Tool calling](https://docs.ollama.com/capabilities/tool-calling), [Structured outputs](https://docs.ollama.com/capabilities/structured-outputs) |
| Qwen3 4B default | Tool-capable, quantized, modest download size; quality still needs local testing | [Qwen3 4B model card](https://ollama.com/library/qwen3:4b) |
| Qwen3 1.7B / 8B / 14B options | Offers smaller-memory and stronger-model experiments; no performance claim | [1.7B](https://ollama.com/library/qwen3:1.7b), [8B](https://ollama.com/library/qwen3:8b), [14B](https://ollama.com/library/qwen3:14b) |
| Nomic embeddings v1.5 | Small local embedding model with documented query/document prefixes | [Ollama model](https://ollama.com/library/nomic-embed-text), [Publisher model card](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) |
| Chroma PersistentClient | Embedded persistent vector store with supplied vectors and metadata filters | [Chroma docs](https://docs.trychroma.com/docs/overview/getting-started), [Python package](https://pypi.org/project/chromadb/) |
| Streamlit | Python-native chat, upload widgets and an automated app test API | [Official docs](https://docs.streamlit.io/), [Package](https://pypi.org/project/streamlit/) |
| BeautifulSoup + stdlib HTTPS | Small deterministic HTML extraction and explicit network restrictions; no hidden crawler | [BeautifulSoup documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/) |
| Python AST | Structured definitions and source line metadata without importing the source | [Python AST reference](https://docs.python.org/3/library/ast.html) |
| Bonobo | Compact realistic Python ETL internals and explicit Apache-2.0 license | [Repository](https://github.com/python-bonobo/bonobo) |

Ollama's official latest-release endpoint resolved to **v0.40.15** during the build:
[release](https://github.com/ollama/ollama/releases/tag/v0.40.15). Ollama itself was not
installed or executed in this environment. Use that release or an approved compatible
version, then run local acceptance checks and record the version/digests actually used.

Qwen3's listed quantized variants and Nomic v1.5 use Apache-2.0 licenses at the referenced
publisher pages. Verify licenses for any replacement model and your intended use. Local
runtime memory can exceed model file size substantially; listed context maxima are not
a recommendation to allocate those maxima on a laptop.

Qwen3-embedding 0.6B was considered as an alternative:
[official Ollama page](https://ollama.com/library/qwen3-embedding). It offers a larger-context
option but increases the model footprint. The MVP uses the smaller Nomic model and bounded
subspans. Swapping embedding families requires reindexing and may require different query
formatting; it is not presented as a free quality upgrade.

BeautifulSoup was selected over adding trafilatura because the MVP fetches individual
approved technical pages with explicit heading retention. This reduces dependencies and
keeps extraction behavior visible. It does not claim superior extraction across arbitrary
websites; JavaScript portals fall back to permitted local files.

The original reference's external inference, generated system summaries and large
cross-repository knowledge layers are outside the local MVP. The selected architecture
retains retrieval diversity, caching and tracing without inheriting that infrastructure.

Local-only server configuration follows the [official Ollama FAQ](https://docs.ollama.com/faq).
Cloud disabling must be applied to the Ollama server process and followed by a restart.
The application additionally rejects non-loopback inference endpoints.
