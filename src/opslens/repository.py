"""Safe ZIP reading and conservative static analysis. Never imports uploaded code."""

import ast
import io
import re
import stat
import zipfile
from pathlib import PurePosixPath

from .types import digest, make_chunk

EXTENSIONS = {".py", ".sql", ".yaml", ".yml", ".json", ".xml", ".sh", ".bash", ".md", ".txt", ".toml", ".rst"}
EXCLUDED = {
    ".git",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".aws",
    ".ssh",
    ".azure",
    "secrets",
    ".idea",
}
RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(10)), *(f"LPT{i}" for i in range(10))}
SECRET = re.compile(
    r"(?i)(password|passwd|secret|api[_-]?key|access[_-]?token|private[_-]?key)\s*[=:]\s*['\"]?[^\s'\",}]{4,}"
)


def safe_path(name: str):
    if not name or "\\" in name or "\x00" in name or any(ord(c) < 32 for c in name):
        raise ValueError("Unsafe archive path.")
    p = PurePosixPath(name)
    if p.is_absolute() or any(x in {"..", "."} for x in name.rstrip("/").split("/")):
        raise ValueError("Archive path traversal rejected.")
    if any(":" in x or x.endswith((" ", ".")) or x.split(".")[0].upper() in RESERVED for x in p.parts):
        raise ValueError("Unsafe Windows archive path.")
    if len(name) > 240 or not p.parts:
        raise ValueError("Archive path too long or empty.")
    return p


def allowed(p):
    name = p.name.lower()
    return (
        not (
            set(x.lower() for x in p.parts) & EXCLUDED
            or name.startswith(".env")
            or any(x in name for x in ("credential", "secret", "id_rsa", "id_ed25519"))
        )
        and p.suffix.lower() in EXTENSIONS
    )


def analyze_python(text, path):
    """Call targets are syntactic candidates, not a resolved runtime call graph."""
    try:
        tree = ast.parse(text, filename=path)
    except (SyntaxError, RecursionError):
        return {"symbols": [], "imports": [], "calls": [], "parse_error": True}
    symbols, imports, calls = [], [], []

    class Visitor(ast.NodeVisitor):
        scope = []

        def visit_Import(self, node):
            imports.extend(
                {"module": x.name, "alias": x.asname or "", "line": node.lineno} for x in node.names
            )

        def visit_ImportFrom(self, node):
            imports.append(
                {
                    "module": "." * node.level + (node.module or ""),
                    "names": [x.name for x in node.names],
                    "line": node.lineno,
                }
            )

        def definition(self, node, kind):
            qname = ".".join([*self.scope, node.name])
            symbols.append(
                {
                    "name": node.name,
                    "qualified_name": qname,
                    "kind": kind,
                    "path": path,
                    "start_line": min([node.lineno] + [d.lineno for d in node.decorator_list]),
                    "end_line": node.end_lineno,
                    "docstring": ast.get_docstring(node) or "",
                    "signature": f"{node.name}({ast.unparse(node.args)})"
                    if kind == "function"
                    else node.name,
                }
            )
            self.scope.append(node.name)
            self.generic_visit(node)
            self.scope.pop()

        def visit_FunctionDef(self, node):
            self.definition(node, "function")

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_ClassDef(self, node):
            self.definition(node, "class")

        def visit_Call(self, node):
            calls.append(
                {
                    "caller": ".".join(self.scope) or "<module>",
                    "target": ast.unparse(node.func)[:200],
                    "line": node.lineno,
                    "path": path,
                    "certainty": "syntactic candidate",
                }
            )
            self.generic_visit(node)

    Visitor().visit(tree)
    return {"symbols": symbols, "imports": imports, "calls": calls, "parse_error": False}


def code_chunks(text, path, repo, source_hash):
    lines = text.splitlines()
    analysis = (
        analyze_python(text, path) if path.endswith(".py") else {"symbols": [], "imports": [], "calls": []}
    )
    base = {
        "kind": "code",
        "name": path,
        "path": path,
        "repository": repo,
        "file_type": PurePosixPath(path).suffix,
        "document_id": digest(repo + ":" + path)[:20],
        "source_hash": source_hash,
        "version": "",
        "page": 0,
    }
    output, covered = [], set()
    # Functions/classes keep AST boundaries; long bodies split into bounded windows.
    ranges = [(s["start_line"], s["end_line"], s["qualified_name"]) for s in analysis["symbols"]]
    ranges += [(i, min(i + 49, len(lines)), "<module>") for i in range(1, len(lines) + 1, 50)]
    for start, end, symbol in ranges:
        for a in range(start, end + 1, 45):
            b = min(a + 49, end)
            if symbol == "<module>" and all(i in covered for i in range(a, b + 1)):
                continue
            body = "\n".join(lines[a - 1 : b])
            if not body.strip():
                continue
            # Oversized lines are rejected at ingestion; chunks are further text-bounded.
            if len(body) > 10000:
                for ln in range(a, b + 1):
                    output.append(
                        make_chunk(
                            lines[ln - 1],
                            {**base, "section": symbol, "symbol": symbol, "start_line": ln, "end_line": ln},
                            len(output),
                        )
                    )
            else:
                output.append(
                    make_chunk(
                        body,
                        {**base, "section": symbol, "symbol": symbol, "start_line": a, "end_line": b},
                        len(output),
                    )
                )
            covered.update(range(a, b + 1))
    return output, analysis


def read_repo_zip(data, repo, settings):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", repo):
        raise ValueError("Repository label: 1–48 letters, digits, underscores or hyphens.")
    if len(data) > settings.max_upload_mb * 1024**2:
        raise ValueError("ZIP upload limit exceeded.")
    files, skipped, seen = {}, [], set()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries = z.infolist()
        if len(entries) > settings.max_repo_files:
            raise ValueError("Archive entry limit exceeded.")
        if sum(x.file_size for x in entries) > settings.max_expanded_mb * 1024**2:
            raise ValueError("Expanded archive limit exceeded.")
        for info in entries:
            p = safe_path(info.filename)
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in {0, stat.S_IFREG, stat.S_IFDIR}):
                raise ValueError("Links and special archive entries are forbidden.")
            if info.flag_bits & 1:
                raise ValueError("Encrypted archive entries are forbidden.")
            key = str(p).casefold()
            if key in seen:
                raise ValueError("Duplicate or case-colliding archive path.")
            seen.add(key)
            if info.is_dir():
                continue
            if info.file_size / max(info.compress_size, 1) > 200:
                raise ValueError("Suspicious ZIP compression ratio.")
            if not allowed(p) or info.file_size > settings.max_file_bytes:
                skipped.append(str(p))
                continue
            raw = z.read(info)
            if b"\x00" in raw:
                skipped.append(str(p))
                continue
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                skipped.append(str(p))
                continue
            if (
                SECRET.search(text)
                or "-----BEGIN " in text
                or any(len(line) > 10000 for line in text.splitlines())
            ):
                skipped.append(str(p))
                continue
            files[str(p)] = text
    if not files:
        raise ValueError("No eligible source files found.")
    # Strip only one common wrapper directory, as used by GitHub ZIP downloads.
    first = {PurePosixPath(p).parts[0] for p in files}
    if len(first) == 1 and all(len(PurePosixPath(p).parts) > 1 for p in files):
        files = {str(PurePosixPath(*PurePosixPath(p).parts[1:])): t for p, t in files.items()}
    chunks, analyses = [], {}
    for path, text in files.items():
        new, analysis = code_chunks(text, path, repo, digest(text))
        chunks.extend(new)
        analyses[path] = analysis
    return {"files": files, "analyses": analyses, "chunks": chunks, "skipped": skipped, "hash": digest(data)}
