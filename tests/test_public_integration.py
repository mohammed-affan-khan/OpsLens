from opslens.config import ROOT
from opslens.repository import read_repo_zip
from opslens.tools import ToolService


def test_public_repo_chroma_search_and_navigation(store, settings):
    blob = (ROOT / "sample_data/bonobo-public.zip").read_bytes()
    parsed = read_repo_zip(blob, "bonobo", settings)
    store.ingest_repo("bonobo", parsed)
    tools = ToolService(store, settings, "bonobo")
    found = tools.execute("find_function_definition", {"function_name": "NodeExecutionContext.step"})
    assert found["ok"] and found["symbols"]
    evidence = found["evidence"][0]
    assert evidence["meta"]["path"] == "bonobo/execution/contexts/node.py"
    assert "UnrecoverableError" in evidence["text"] and "self.fatal" in evidence["text"]
    hits = tools.execute("search_repository", {"query": "NodeExecutionContext UnrecoverableError fatal"})
    assert hits["ok"] and hits["evidence"]
    assert any(e["meta"]["path"] == "bonobo/execution/contexts/node.py" for e in hits["evidence"])
    refs = tools.execute("find_code_references", {"symbol_name": "step"})
    assert refs["ok"] and refs["references"]
