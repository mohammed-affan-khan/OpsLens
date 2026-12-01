import pytest
from conftest import HashEmbeddings, archive

from opslens.documents import load_document
from opslens.repository import read_repo_zip
from opslens.store import KnowledgeStore
from opslens.tools import CONTRACTS, ToolService


def test_incremental_and_persistent(store, settings):
    chunks = load_document("a.md", b"# Retry\nRetry limit is three attempts.")
    assert store.ingest(chunks)["changed_sources"] == 1
    count = store.embeddings.calls
    assert store.ingest(chunks)["unchanged"]
    assert store.embeddings.calls == count
    other = KnowledgeStore(settings, HashEmbeddings())
    assert other.search("retry limit")[0].meta["name"] == "a.md"


def test_changed_and_removed_chunks(store):
    store.ingest(load_document("a.md", b"# One\nA first setting.\n# Two\nA second setting."))
    store.ingest(load_document("a.md", b"# New\nA replacement setting."))
    assert len(store.chunks("documents")) == 1
    assert store.chunks("documents")[0].meta["section"] == "New"


def test_version_only_update(store):
    store.ingest(load_document("a.md", b"# Retry\nThree attempts.", "1"))
    store.ingest(load_document("a.md", b"# Retry\nThree attempts.", "2"))
    assert store.chunks("documents")[0].meta["version"] == "2"


def test_failed_update_preserves_previous_revision(store, monkeypatch):
    old = load_document("a.md", b"# Stable\nThe previous source is intact.")
    store.ingest(old)

    def fail(*a, **k):
        raise RuntimeError("Embedding unavailable")

    monkeypatch.setattr(store.embeddings, "embed", fail)
    with pytest.raises(RuntimeError):
        store.ingest(load_document("a.md", b"# New\nNew text."))
    assert [x.id for x in store.chunks("documents")] == [x.id for x in old]


def test_repo_deleted_file_removed(store, settings):
    store.ingest_repo("demo", read_repo_zip(archive({"a.py": "x=1", "b.py": "y=2"}), "demo", settings))
    store.ingest_repo("demo", read_repo_zip(archive({"a.py": "x=3"}), "demo", settings))
    assert list(store.repo("demo")["files"]) == ["a.py"]
    assert {c.meta["path"] for c in store.chunks("repository")} == {"a.py"}


def test_namespace_isolation_and_filters(demo, settings):
    tool = ToolService(demo, settings, "synthetic-etl")
    d = tool.execute("search_documents", {"query": "retry"})
    c = tool.execute("search_repository", {"query": "run_job"})
    assert d["evidence"] and all(x["meta"]["kind"] == "document" for x in d["evidence"])
    assert c["evidence"] and all(x["meta"]["kind"] == "code" for x in c["evidence"])
    assert not tool.execute("search_repository", {"query": "run", "filters": {"repository": "other"}})["ok"]


def test_all_tool_contracts(demo, settings):
    tool = ToolService(demo, settings, "synthetic-etl")
    docs = tool.execute("search_documents", {"query": "retry settings"})["evidence"]
    assert len(docs) >= 2
    cases = {
        "list_indexed_documents": {},
        "get_document_metadata": {"document_id": docs[0]["meta"]["document_id"]},
        "read_document_section": {"document_id": docs[0]["meta"]["document_id"], "section_id": docs[0]["id"]},
        "compare_document_sections": {"source_a": docs[0]["id"], "source_b": docs[1]["id"]},
        "read_repository_file": {"path": "runner.py", "start_line": 15, "end_line": 26},
        "find_function_definition": {"function_name": "run_job"},
        "find_code_references": {"symbol_name": "run_pipeline"},
        "list_repository_files": {},
        "search_repository": {"query": "run_job"},
    }
    for name, args in cases.items():
        result = tool.execute(name, args)
        assert result["ok"], (name, result)
    assert not tool.execute("read_repository_file", {"path": "../outside", "start_line": 1, "end_line": 10})[
        "ok"
    ]
    assert not tool.execute("read_repository_file", {"path": "runner.py", "start_line": 10, "end_line": 5})[
        "ok"
    ]
    assert not tool.execute("read_repository_file", {"path": "runner.py", "start_line": "1", "end_line": 10})[
        "ok"
    ]
    assert not tool.execute("find_function_definition", {"function_name": "run", "extra": True})["ok"]
    assert not tool.execute("execute_shell", {})["ok"]
    assert len(tool.schemas(list(CONTRACTS))) == 10  # Web disabled.


def test_embedding_model_mismatch(store, settings):
    other = HashEmbeddings()
    other.model = "different"
    with pytest.raises(ValueError, match="model changed"):
        KnowledgeStore(settings, other)
