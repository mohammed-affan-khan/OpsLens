"""Create a clean source ZIP from an explicit allowlist. No data directory is exported."""

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT.parent / "exports" / "OpsLens-Agentic-AI-RAG.zip"
ROOT_FILES = {
    "README.md",
    "LICENSE",
    "THIRD_PARTY_NOTICES.md",
    "pyproject.toml",
    "app.py",
    "requirements.txt",
    "requirements-dev.txt",
    "requirements-windows.lock.txt",
    ".gitignore",
    ".env.example",
}
DIRECTORIES = {"src", "config", "skills", "docs", "tests", "scripts", "sample_data", ".streamlit"}
EVALUATION_FILES = {
    "README.md",
    "RESULTS.md",
    "run.py",
    "questions.json",
    "fixture-results.json",
    "pytest-results.xml",
    "dependency-snapshot-linux.txt",
    "public-repo-results.json",
    "verification.json",
}
IGNORED = {"__pycache__", ".pytest_cache", ".ruff_cache"}


def selected_files():
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if (
            not path.is_file()
            or path.is_symlink()
            or any(part in IGNORED or part.endswith(".egg-info") for part in rel.parts)
        ):
            continue
        if path.suffix == ".pyc" or path.name == ".env":
            continue
        if (len(rel.parts) == 1 and path.name in ROOT_FILES) or rel.parts[0] in DIRECTORIES:
            yield path, rel
        elif rel.parts[0] == "evaluation" and len(rel.parts) == 2 and path.name in EVALUATION_FILES:
            yield path, rel


def main():
    DEST.parent.mkdir(parents=True, exist_ok=True)
    files = list(selected_files())
    manifest = {str(rel).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p, rel in files}
    with zipfile.ZipFile(DEST, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, rel in files:
            archive.write(path, "opslens/" + rel.as_posix())
        archive.writestr("opslens/PACKAGE_MANIFEST.json", json.dumps(manifest, indent=2) + "\n")
    with zipfile.ZipFile(DEST) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("ZIP integrity check failed.")
    print(
        json.dumps(
            {
                "archive": str(DEST),
                "files": len(files) + 1,
                "bytes": DEST.stat().st_size,
                "sha256": hashlib.sha256(DEST.read_bytes()).hexdigest(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
