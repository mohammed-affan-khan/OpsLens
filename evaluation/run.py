"""Offline fixture checks, or opt-in evaluation against real local Ollama models.

The fixture route measures search plumbing with test embeddings. It cannot
measure semantic embedding quality, autonomous model quality, or inference latency.
"""

import argparse
import json
import statistics
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from opslens.config import ROOT, load_settings
from opslens.documents import load_document
from opslens.models import Embeddings, Ollama, route
from opslens.repository import read_repo_zip
from opslens.service import investigator
from opslens.store import KnowledgeStore


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--real", action="store_true", help="Use real local embeddings and answer generation")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--output", type=Path, default=ROOT / "evaluation/local_results.json")
    args = p.parse_args()
    s = load_settings()
    s.offline = True
    cases = json.loads((ROOT / "evaluation/questions.json").read_text())[: args.limit]
    rows = []
    with tempfile.TemporaryDirectory(prefix="opslens-eval-") as temporary:
        s.data_dir = Path(temporary)
        llm = Ollama(s) if args.real else None
        if args.real:
            llm.check()
            embedder = Embeddings(s, llm)
        else:
            sys.path.insert(0, str(ROOT / "tests"))
            from conftest import HashEmbeddings

            embedder = HashEmbeddings()
        store = KnowledgeStore(s, embedder)
        for doc in sorted((ROOT / "sample_data/docs").glob("*.md")):
            store.ingest(load_document(doc.name, doc.read_bytes()))
        blob = (ROOT / "sample_data/synthetic-etl.zip").read_bytes()
        store.ingest_repo("synthetic-etl", read_repo_zip(blob, "synthetic-etl", s))
        for case in cases:
            started = time.monotonic()
            hits = []
            for kind in case.get("search_namespaces", []):
                filters = {"repository": "synthetic-etl"} if kind == "repository" else None
                hits.extend(store.search(case["question"], kind, filters, 6))
            matched = [
                any(all(str(h.meta.get(k, "")) == str(v) for k, v in target.items()) for h in hits)
                for target in case.get("expected_evidence", [])
            ]
            row = {
                "id": case["id"],
                "question": case["question"],
                "source_recall_at_6_per_namespace": sum(matched) / len(matched) if matched else None,
                "retrieval_seconds": round(time.monotonic() - started, 4),
                "retrieved": [{"id": h.id, "meta": h.meta} for h in hits],
                "expected_skill": case["skill"],
                "selected_skill": route(case["question"], "Auto", s)[0],
                "model_routing_correct": route(case["question"], "Auto", s)[0] == case["skill"],
                "manual_groundedness": None,
                "manual_task_completion": None,
                "manual_citation_entailment": None,
            }
            if args.real:
                r = investigator(s, llm, store, "synthetic-etl").run(
                    case["question"], case.get("mode", "Auto")
                )
                used = {t.get("tool") for t in r.trace if t.get("ok")}
                groups = case.get("required_tool_groups", [])
                row.update(
                    {
                        "run": r.as_dict(),
                        "required_tool_coverage": sum(bool(used & set(g)) for g in groups) / len(groups)
                        if groups
                        else None,
                    }
                )
            rows.append(row)
        eligible = [
            r["source_recall_at_6_per_namespace"]
            for r in rows
            if r["source_recall_at_6_per_namespace"] is not None
        ]
        report = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "mode": "real_local_models" if args.real else "deterministic_fixture_no_real_inference",
            "embedding_model": embedder.model,
            "cases": len(rows),
            "source_recall_at_6_per_namespace": statistics.mean(eligible) if eligible else None,
            "routing_accuracy": sum(r["model_routing_correct"] for r in rows) / len(rows),
            "real_inference_executed": args.real,
            "citation_accuracy": None,
            "groundedness": None,
            "agent_task_completion": None,
            "notes": "Source recall is not chunk recall. Cross-source cases pool up to 6 hits from each namespace. "
            "Citation entailment, groundedness and task completion require human review. "
            "Fixture latency is not model inference latency.",
            "results": rows,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in report.items() if k != "results"}, indent=2))


if __name__ == "__main__":
    main()
