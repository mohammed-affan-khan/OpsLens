import argparse
import json
from pathlib import Path

from .config import ROOT, load_settings
from .documents import load_document
from .repository import read_repo_zip
from .service import build_services, investigator


def main():
    parser = argparse.ArgumentParser(description="OpsLens local CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Check Ollama and required model names")
    sub.add_parser("demo", help="Index synthetic sample documents and source ZIP")
    sub.add_parser("sources", help="List indexed source metadata")
    p = sub.add_parser("ingest-doc")
    p.add_argument("path", type=Path)
    p.add_argument("--version", default="")
    p = sub.add_parser("ingest-repo")
    p.add_argument("path", type=Path)
    p.add_argument("--name", required=True)
    p = sub.add_parser("ask")
    p.add_argument("question")
    p.add_argument("--repo")
    p.add_argument("--mode", default="Auto", choices=["Auto", "Standard RAG", "Agentic AI"])
    args = parser.parse_args()
    s = load_settings()
    llm, store = build_services(s)
    if args.command == "doctor":
        models = llm.check()
        missing = sorted({s.small_model, s.strong_model, s.embedding_model} - set(models))
        print(
            json.dumps(
                {
                    "ollama_reachable": True,
                    "missing_models": missing,
                    "offline": s.offline,
                    "data_dir": str(s.data_dir),
                },
                indent=2,
            )
        )
        if missing:
            raise SystemExit(1)
    elif args.command == "demo":
        for path in sorted((ROOT / "sample_data/docs").glob("*.md")):
            print(store.ingest(load_document(path.name, path.read_bytes())))
        archive = (ROOT / "sample_data/synthetic-etl.zip").read_bytes()
        print(store.ingest_repo("synthetic-etl", read_repo_zip(archive, "synthetic-etl", s)))
    elif args.command == "ingest-doc":
        print(store.ingest(load_document(args.path.name, args.path.read_bytes(), args.version)))
    elif args.command == "ingest-repo":
        parsed = read_repo_zip(args.path.read_bytes(), args.name, s)
        print(store.ingest_repo(args.name, parsed))
    elif args.command == "sources":
        print(json.dumps(store.sources(), indent=2))
    elif args.command == "ask":
        r = investigator(s, llm, store, args.repo).run(args.question, args.mode)
        print(r.answer)
        print(
            json.dumps(
                {"skill": r.skill, "model": r.model, "trace": r.trace, "seconds": r.elapsed_seconds}, indent=2
            )
        )


if __name__ == "__main__":
    main()
