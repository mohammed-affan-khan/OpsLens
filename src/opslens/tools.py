import difflib
import time

from pydantic import BaseModel, ConfigDict, Field

from .repository import safe_path
from .types import make_chunk


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Empty(Input):
    pass


class Search(Input):
    query: str = Field(min_length=1, max_length=1500)
    filters: dict[str, str | int] = Field(default_factory=dict)


class DocId(Input):
    document_id: str = Field(min_length=1, max_length=64)


class Section(DocId):
    section_id: str = Field(min_length=1, max_length=64)


class Compare(Input):
    source_a: str = Field(description="Exact chunk/section ID", max_length=64)
    source_b: str = Field(description="Exact chunk/section ID", max_length=64)


class ReadFile(Input):
    path: str = Field(min_length=1, max_length=240)
    start_line: int = Field(default=1, ge=1)
    end_line: int = Field(default=80, ge=1)


class Symbol(Input):
    function_name: str = Field(min_length=1, max_length=200)


class Reference(Input):
    symbol_name: str = Field(min_length=1, max_length=200)


class URL(Input):
    url: str = Field(max_length=2000)


CONTRACTS = {
    "search_documents": (
        Search,
        "Hybrid search over indexed technical documents. Returns evidence IDs and sections.",
    ),
    "read_document_section": (Section, "Read a known document section using IDs from search results."),
    "list_indexed_documents": (Empty, "List indexed document IDs, names, versions and source URLs."),
    "get_document_metadata": (DocId, "Get metadata for one indexed document ID."),
    "compare_document_sections": (Compare, "Read two exact section IDs and produce a literal text diff."),
    "search_repository": (Search, "Hybrid search within the selected repository; use before reading files."),
    "read_repository_file": (
        ReadFile,
        "Read up to 120 lines from a path in the selected safe repository snapshot.",
    ),
    "find_function_definition": (
        Symbol,
        "Find Python functions/classes by name; returns actual source evidence.",
    ),
    "find_code_references": (
        Reference,
        "Find syntactic call/import references. Candidates are not resolved runtime calls.",
    ),
    "list_repository_files": (Empty, "List paths and Python imports in the selected repository."),
    "fetch_public_documentation": (
        URL,
        "Fetch one previously approved documentation URL. No browsing or URL invention.",
    ),
}


class ToolService:
    def __init__(self, store, settings, repo=None, web=None):
        self.store, self.s, self.repo_id, self.web = store, settings, repo, web

    def schemas(self, names):
        return [
            {
                "type": "function",
                "function": {
                    "name": n,
                    "description": CONTRACTS[n][1],
                    "parameters": CONTRACTS[n][0].model_json_schema(),
                },
            }
            for n in names
            if n in CONTRACTS and (n != "fetch_public_documentation" or (not self.s.offline and self.web))
        ]

    def execute(self, name, args):
        start = time.monotonic()
        try:
            if name not in CONTRACTS:
                raise ValueError("Unknown tool.")
            values = CONTRACTS[name][0].model_validate(args).model_dump()
            result = getattr(self, name)(**values)
            # The agent sees bounded JSON. Full evidence remains in the separate evidence ledger.
            return {"ok": True, **result, "duration_ms": round((time.monotonic() - start) * 1000)}
        except Exception as e:
            # Error strings may contain source or paths; return only stable, privacy-safe codes.
            return {
                "ok": False,
                "error": type(e).__name__,
                "hint": "Check arguments and indexed sources; access may be restricted.",
                "evidence": [],
                "duration_ms": round((time.monotonic() - start) * 1000),
            }

    def _hits(self, hits):
        return {"evidence": [c.evidence() for c in hits]}

    def search_documents(self, query, filters=None):
        if set(filters or {}) - {"document_id", "version", "name", "page"}:
            raise ValueError("Unsupported document filter.")
        return self._hits(self.store.search(query, "documents", filters))

    def search_repository(self, query, filters=None):
        self.store.repo(self.repo_id)
        if set(filters or {}) - {"path", "file_type", "symbol"}:
            raise ValueError("Unsupported code filter.")
        return self._hits(
            self.store.search(query, "repository", {**(filters or {}), "repository": self.repo_id})
        )

    def _section(self, sid, docid=None):
        for c in self.store.chunks("documents"):
            if c.id == sid and (docid is None or c.meta["document_id"] == docid):
                return c
        raise ValueError("Unknown section ID.")

    def read_document_section(self, document_id, section_id):
        return self._hits([self._section(section_id, document_id)])

    def list_indexed_documents(self):
        rows = self.store.sources("documents")
        return {
            "documents": [
                {k: s.get(k, "") for k in ("document_id", "name", "version", "source_url")}
                for s in rows[:100]
            ],
            "total": len(rows),
            "evidence": [],
        }

    def get_document_metadata(self, document_id):
        rows = [s for s in self.store.sources("documents") if s["document_id"] == document_id]
        if not rows:
            raise ValueError("Unknown document.")
        return {"metadata": {k: v for k, v in rows[0].items() if k != "chunk_ids"}, "evidence": []}

    def compare_document_sections(self, source_a, source_b):
        a, b = self._section(source_a), self._section(source_b)
        return {
            **self._hits([a, b]),
            "diff": "\n".join(
                difflib.unified_diff(
                    a.text.splitlines(), b.text.splitlines(), fromfile=a.meta["name"], tofile=b.meta["name"]
                )
            )[:6000],
        }

    def read_repository_file(self, path, start_line=1, end_line=80):
        safe_path(path)
        if end_line < start_line or end_line - start_line >= 120:
            raise ValueError("Read a positive range of at most 120 lines.")
        snapshot = self.store.repo(self.repo_id)
        if path not in snapshot["files"]:
            raise ValueError("Path outside the indexed safe snapshot.")
        lines = snapshot["files"][path].splitlines()
        if start_line > len(lines):
            raise ValueError("Start line exceeds file length.")
        end_line = min(end_line, len(lines))
        selected = []
        for line in lines[start_line - 1 : end_line]:
            if sum(map(len, selected)) + len(line) > 10000:
                break
            selected.append(line)
        if not selected:
            raise ValueError("Requested line is too large.")
        end_line = start_line + len(selected) - 1
        c = make_chunk(
            "\n".join(selected),
            {
                "kind": "code",
                "name": path,
                "path": path,
                "repository": self.repo_id,
                "document_id": f"read:{self.repo_id}:{path}",
                "section": "file excerpt",
                "start_line": start_line,
                "end_line": end_line,
            },
        )
        return self._hits([c])

    def find_function_definition(self, function_name):
        evidence, symbols = [], []
        for path, a in self.store.repo(self.repo_id)["analyses"].items():
            for sym in a["symbols"]:
                if function_name in {sym["name"], sym["qualified_name"]} and len(symbols) < 8:
                    symbols.append(sym)
                    evidence.extend(
                        self.read_repository_file(
                            path, sym["start_line"], min(sym["end_line"], sym["start_line"] + 79)
                        )["evidence"]
                    )
        return {"symbols": symbols, "evidence": evidence}

    def find_code_references(self, symbol_name):
        refs, evidence = [], []
        for path, a in self.store.repo(self.repo_id)["analyses"].items():
            for call in a["calls"]:
                if call["target"].split(".")[-1] == symbol_name.split(".")[-1] and len(refs) < 12:
                    refs.append(call)
                    evidence.extend(
                        self.read_repository_file(path, max(1, call["line"] - 2), call["line"] + 2)[
                            "evidence"
                        ]
                    )
            for imp in a["imports"]:
                if symbol_name in imp["module"] or symbol_name in imp.get("names", []):
                    if len(refs) < 12:
                        refs.append({**imp, "path": path, "certainty": "syntactic import"})
                        evidence.extend(self.read_repository_file(path, imp["line"], imp["line"])["evidence"])
        return {
            "references": refs,
            "evidence": evidence,
            "limitation": "No dynamic dispatch or runtime resolution.",
        }

    def list_repository_files(self):
        r = self.store.repo(self.repo_id)
        return {
            "files": [
                {"path": p, "imports": a["imports"][:12]} for p, a in list(r["analyses"].items())[:120]
            ],
            "total": len(r["files"]),
            "evidence": [],
        }

    def fetch_public_documentation(self, url):
        if not self.web:
            raise ValueError("Live web tool unavailable.")
        chunks = self.web.fetch(url)
        # Live fetch is ephemeral, not an agent-authorized persistent mutation.
        return self._hits(chunks[:6])
