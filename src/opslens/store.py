"""Chroma is persistent. SQLite publishes active revisions atomically.

Staged vector chunks are invisible until a manifest revision is committed. A failed
upload leaves the preceding revision usable; orphan staging rows can be cleaned later.
"""

import json
import re
import sqlite3
import threading
from collections import defaultdict

import chromadb
from chromadb.config import Settings as ChromaSettings
from rank_bm25 import BM25Okapi

from .types import Chunk, digest


def tokens(text):
    return re.findall(r"[a-z0-9]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", text).lower())


class KnowledgeStore:
    def __init__(self, settings, embeddings):
        self.s, self.embeddings = settings, embeddings
        self.lock = threading.RLock()
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        self.dbpath = settings.data_dir / "catalog.sqlite3"
        self.client = chromadb.PersistentClient(
            path=str(settings.data_dir / "chroma"), settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.collections = {
            k: self.client.get_or_create_collection(
                k, embedding_function=None, metadata={"hnsw:space": "cosine"}
            )
            for k in ("documents", "repository")
        }
        with self.db() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY, hash TEXT, kind TEXT, chunks TEXT, meta TEXT)"
            )
            db.execute("CREATE TABLE IF NOT EXISTS repos (id TEXT PRIMARY KEY, snapshot TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
            old = db.execute("SELECT value FROM settings WHERE key='embedding_model'").fetchone()
            if old and old[0] != embeddings.model:
                raise ValueError("Embedding model changed. Choose a fresh OPSLENS_DATA_DIR and reindex.")
            db.execute("INSERT OR IGNORE INTO settings VALUES ('embedding_model', ?)", (embeddings.model,))

    def db(self):
        return sqlite3.connect(self.dbpath, timeout=30)

    def sources(self, kind=None):
        with self.db() as db:
            rows = db.execute("SELECT id,hash,kind,chunks,meta FROM sources").fetchall()
        return [
            {"document_id": a, "hash": b, "kind": c, "chunk_ids": json.loads(d), **json.loads(e)}
            for a, b, c, d, e in rows
            if kind is None or c == kind
        ]

    def _stage(self, chunks):
        grouped = defaultdict(list)
        for c in chunks:
            grouped[c.meta["document_id"]].append(c)
        revisions = []
        old = {x["document_id"]: x for x in self.sources()}
        for docid, group in grouped.items():
            fingerprint = digest("".join(c.id for c in group))
            kind = "documents" if group[0].meta["kind"] == "document" else "repository"
            if docid in old and old[docid]["hash"] == fingerprint:
                continue
            collection = self.collections[kind]
            for start in range(0, len(group), 24):
                batch = group[start : start + 24]
                vec = self.embeddings.embed([c.text for c in batch])
                collection.upsert(
                    ids=[c.id for c in batch],
                    documents=[c.text for c in batch],
                    metadatas=[c.meta for c in batch],
                    embeddings=vec,
                )
            revisions.append(
                (docid, fingerprint, kind, json.dumps([c.id for c in group]), json.dumps(group[0].meta))
            )
        return revisions

    def ingest(self, chunks):
        if not chunks:
            raise ValueError("No chunks to index.")
        with self.lock:
            revisions = self._stage(chunks)
            with self.db() as db:
                db.executemany("INSERT OR REPLACE INTO sources VALUES (?,?,?,?,?)", revisions)
            self.cleanup()
        return {"changed_sources": len(revisions), "chunks": len(chunks), "unchanged": not bool(revisions)}

    def ingest_repo(self, repo, parsed):
        with self.lock:
            revisions = self._stage(parsed["chunks"])
            current = {c.meta["document_id"] for c in parsed["chunks"]}
            snapshot = {k: v for k, v in parsed.items() if k != "chunks"}
            with self.db() as db:
                for old in self.sources("repository"):
                    if old.get("repository") == repo and old["document_id"] not in current:
                        db.execute("DELETE FROM sources WHERE id=?", (old["document_id"],))
                db.executemany("INSERT OR REPLACE INTO sources VALUES (?,?,?,?,?)", revisions)
                db.execute("INSERT OR REPLACE INTO repos VALUES (?,?)", (repo, json.dumps(snapshot)))
            self.cleanup()
        return {
            "repository": repo,
            "files": len(parsed["files"]),
            "changed_sources": len(revisions),
            "chunks": len(parsed["chunks"]),
            "skipped_files": len(parsed["skipped"]),
        }

    def repos(self):
        with self.db() as db:
            return [r[0] for r in db.execute("SELECT id FROM repos ORDER BY id")]

    def repo(self, name):
        with self.db() as db:
            row = db.execute("SELECT snapshot FROM repos WHERE id=?", (name,)).fetchone()
        if not row:
            raise ValueError("Select an indexed repository first.")
        return json.loads(row[0])

    def cleanup(self):
        """Remove stale staged revisions after publication, including deleted repository files."""
        for kind, col in self.collections.items():
            active = {i for s in self.sources(kind) for i in s["chunk_ids"]}
            stale = [i for i in col.get(include=[])["ids"] if i not in active]
            for start in range(0, len(stale), 500):
                col.delete(ids=stale[start : start + 500])

    def chunks(self, kind, filters=None):
        filters = filters or {}
        rows = self.collections[kind].get(include=["documents", "metadatas"])
        active = {i for s in self.sources(kind) for i in s["chunk_ids"]}
        return [
            Chunk(i, t, m)
            for i, t, m in zip(rows["ids"], rows["documents"], rows["metadatas"])
            if i in active and all(m.get(k) == v for k, v in filters.items())
        ]

    def search(self, query, kind="documents", filters=None, k=None):
        k = k or self.s.top_k
        filters = filters or {}
        with self.lock:
            pool = self.chunks(kind, filters)
            if not pool:
                return []
            byid = {c.id: c for c in pool}
            terms = tokens(query)
            corpus = [tokens(c.text + " " + c.meta.get("section", "") + " " + c.meta["name"]) for c in pool]
            bm = BM25Okapi(corpus)
            scores = bm.get_scores(terms)
            # Tiny corpora can have zero/negative IDF. Actual lexical overlap still qualifies.
            lexical = [
                pool[i].id
                for i in sorted(range(len(pool)), key=lambda i: scores[i], reverse=True)
                if set(terms) & set(corpus[i])
            ][: k * 4]
            vec = self.embeddings.embed([query], query=True)[0]
            where = {"$and": [{a: b} for a, b in filters.items()]} if len(filters) > 1 else filters or None
            res = self.collections[kind].query(
                query_embeddings=[vec], n_results=min(len(pool), k * 4), where=where, include=["distances"]
            )
            # Absolute distance is only a coarse noise gate, not a confidence probability.
            semantic = [i for i, d in zip(res["ids"][0], res["distances"][0]) if i in byid and d <= 0.85]
            fused = defaultdict(float)
            for ranked in (lexical, semantic):
                for rank, cid in enumerate(ranked, 1):
                    fused[cid] += 1 / (60 + rank)
            seen, counts, answer = set(), defaultdict(int), []
            for cid in sorted(fused, key=fused.get, reverse=True):
                c = byid[cid]
                marker = (c.meta["document_id"], c.meta["content_hash"])
                if marker in seen or counts[c.meta["document_id"]] >= 3:
                    continue
                seen.add(marker)
                counts[c.meta["document_id"]] += 1
                answer.append(c)
                if len(answer) == k:
                    break
            return answer
