import hashlib
import io
import json
import math
import re
import zipfile

import pytest

from opslens.config import ROOT, Settings
from opslens.documents import load_document
from opslens.repository import read_repo_zip
from opslens.store import KnowledgeStore


class HashEmbeddings:
    """Deterministic test double. Not a semantic embedding model or a quality benchmark."""

    model = "test-hash-v1"

    def __init__(self):
        self.calls = 0

    def embed(self, texts, query=False):
        self.calls += len(texts)
        out = []
        for text in texts:
            vec = [0.0] * 128
            for token in re.findall(r"[a-z0-9]+", text.lower()):
                index = int(hashlib.sha256(token.encode()).hexdigest()[:8], 16) % len(vec)
                vec[index] += 1
            length = math.sqrt(sum(v * v for v in vec)) or 1
            out.append([v / length for v in vec])
        return out


def archive(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, value in files.items():
            z.writestr(name, value)
    return buf.getvalue()


@pytest.fixture
def settings(tmp_path):
    return Settings(data_dir=tmp_path / "data", model_timeout=2, run_timeout=30)


@pytest.fixture
def store(settings):
    return KnowledgeStore(settings, HashEmbeddings())


@pytest.fixture
def demo(store, settings):
    for p in (ROOT / "sample_data/docs").glob("*.md"):
        store.ingest(load_document(p.name, p.read_bytes()))
    store.ingest_repo(
        "synthetic-etl",
        read_repo_zip((ROOT / "sample_data/synthetic-etl.zip").read_bytes(), "synthetic-etl", settings),
    )
    return store


class ScriptedModel:
    def __init__(self, steps=(), answer=None):
        self.steps = iter(steps)
        self.inputs = []
        self.answer = answer

    def chat(self, model, messages, tools=None, schema=None, timeout=None):
        self.inputs.append(messages)
        if schema:
            evidence = json.loads(messages[-1]["content"].split("\n", 1)[1])
            answer = (
                self.answer(evidence)
                if self.answer
                else {
                    "claims": [
                        {
                            "text": e["text"][:80],
                            "kind": "confirmed",
                            "evidence_id": e["id"],
                            "quote": e["text"][:80],
                        }
                        for e in evidence[:2]
                    ],
                    "insufficient_evidence": False,
                }
            )
            return {"message": {"content": json.dumps(answer)}, "usage": {}}
        step = next(self.steps, None)
        if callable(step):
            step = step(json.loads(messages[-1]["content"].split("\n", 1)[1]))
        return {
            "message": {
                "content": "",
                "tool_calls": [] if step is None else [{"function": {"name": step[0], "arguments": step[1]}}],
            },
            "usage": {},
        }
