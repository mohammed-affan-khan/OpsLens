"""Direct local Ollama HTTP integration; no cloud clients or implicit model pulls."""

import json
import math
import sqlite3
import time

import httpx

from .types import digest


class Ollama:
    def __init__(self, settings):
        self.s = settings
        self.client = httpx.Client(
            base_url=settings.ollama_url,
            timeout=settings.model_timeout,
            trust_env=False,
            follow_redirects=False,
        )

    def check(self):
        r = self.client.get("/api/tags")
        r.raise_for_status()
        return [x["name"] for x in r.json().get("models", [])]

    def request(self, path, payload, timeout=None):
        for attempt in range(2):
            try:
                r = self.client.post(path, json=payload, timeout=timeout or self.s.model_timeout)
                r.raise_for_status()
                return r.json()
            except (httpx.ConnectError, httpx.RemoteProtocolError):
                if attempt:
                    raise RuntimeError(
                        "Ollama unavailable. Start Ollama and run the doctor command."
                    ) from None
                time.sleep(0.25)

    def chat(self, model, messages, tools=None, schema=None, timeout=None):
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": "2m",
            "options": {"temperature": 0, "num_ctx": self.s.num_ctx, "num_predict": 1200},
        }
        if tools:
            payload["tools"] = tools
        if schema:
            payload["format"] = schema
        result = self.request("/api/chat", payload, timeout)
        # Deliberately discard all model thinking/reasoning fields.
        msg = result.get("message", {})
        return {
            "message": {
                "role": "assistant",
                "content": msg.get("content", ""),
                "tool_calls": msg.get("tool_calls", []),
            },
            "usage": {
                k: result[k] for k in ("prompt_eval_count", "eval_count", "total_duration") if k in result
            },
        }


class Embeddings:
    def __init__(self, settings, ollama):
        self.s, self.ollama = settings, ollama
        self.model = settings.embedding_model
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = settings.data_dir / "embedding_cache.sqlite3"
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, vector TEXT NOT NULL)")

    def embed(self, texts, query=False):
        prefix = "search_query: " if query else "search_document: "
        # Nomic v1.5 documents these prefixes; other embedding families have separate conventions.
        prepared = [(prefix + x if self.model.startswith("nomic-embed-text") else x) for x in texts]
        result = []
        with sqlite3.connect(self.path) as db:
            for text in prepared:
                key = digest(self.model + "|" + text)
                row = db.execute("SELECT vector FROM embeddings WHERE key=?", (key,)).fetchone()
                if row:
                    result.append(json.loads(row[0]))
                    continue
                # Long code chunks are pooled from byte-bounded subspans. This also
                # stays below Nomic's default 2K token context without silent truncation.
                parts, part, size = [], [], 0
                for char in text:
                    width = len(char.encode("utf-8"))
                    if size + width > 1600:
                        parts.append("".join(part))
                        part, size = [], 0
                    part.append(char)
                    size += width
                if part:
                    parts.append("".join(part))
                if len(parts) > 1 and self.model.startswith("nomic-embed-text"):
                    parts = [x if x.startswith(prefix) else prefix + x for x in parts]
                r = self.ollama.request(
                    "/api/embed",
                    {"model": self.model, "input": parts, "truncate": False, "keep_alive": "30s"},
                )
                vectors = r["embeddings"]
                if len(vectors) != len(parts):
                    raise ValueError("Ollama returned the wrong number of embeddings.")
                vector = [sum(v[i] for v in vectors) / len(vectors) for i in range(len(vectors[0]))]
                length = math.sqrt(sum(v * v for v in vector)) or 1
                vector = [v / length for v in vector]
                if not vector:
                    raise ValueError("Ollama returned an empty embedding.")
                db.execute("INSERT OR REPLACE INTO embeddings VALUES (?,?)", (key, json.dumps(vector)))
                result.append(vector)
        return result


def route(query, mode, settings):
    q = query.lower()
    if any(x in q for x in ("fail", "error", "troubleshoot", "retry", "retries")):
        skill = "troubleshooting"
    elif any(x in q for x in ("compare", "difference", "configuration", "config")):
        skill = "config_comparison"
    elif any(x in q for x in ("architecture", "flow", "dependencies", "components")):
        skill = "architecture_explainer"
    elif any(x in q for x in ("function", "class", "repository", "code", "caller", "implemented", "module")):
        skill = "code_investigation"
    else:
        skill = "documentation_research"
    actual_mode = (
        ("Standard RAG" if skill == "documentation_research" else "Agentic AI") if mode == "Auto" else mode
    )
    model = settings.small_model if actual_mode == "Standard RAG" else settings.strong_model
    return skill, model, actual_mode
