import hashlib
import math
import re
from typing import Any

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from pypdf import PdfReader

from app.config import CHROMA_DIR, SAMPLE_DATA_DIR
from app.database import get_connection

APPROVED_DOCS_DIR = SAMPLE_DATA_DIR / "approved_docs"


class DeterministicHashEmbedding(EmbeddingFunction):
    """Lightweight offline-safe embedding function for ChromaDB on Python 3.12."""

    def __init__(self, dim: int = 128):
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "chroma_2027_hash_embedding"

    def get_config(self) -> dict[str, Any]:
        return {"dim": self.dim}

    @staticmethod
    def build_from_config(config: dict[str, Any]) -> "DeterministicHashEmbedding":
        return DeterministicHashEmbedding(dim=config.get("dim", 128))

    def __call__(self, input: Documents) -> Embeddings:
        vectors: Embeddings = []
        for text in input:
            vec = [0.0] * self.dim
            tokens = re.findall(r"\w+", text.lower())
            for tok in tokens:
                digest = hashlib.md5(tok.encode("utf-8")).hexdigest()
                idx = int(digest, 16) % self.dim
                vec[idx] += 1.0
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            vectors.append([x / norm for x in vec])
        return vectors


def _get_collection():
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(
        name="colours_2027_knowledge",
        embedding_function=DeterministicHashEmbedding(),
    )


def rebuild_rag_index() -> int:
    """Rebuilds ChromaDB index strictly from Confirmed FAQs and approved rulebook documents."""
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        client.delete_collection("colours_2027_knowledge")
    except Exception:
        pass

    collection = client.create_collection(
        name="colours_2027_knowledge",
        embedding_function=DeterministicHashEmbedding(),
    )

    ids: list[str] = []
    docs: list[str] = []
    metas: list[dict[str, Any]] = []

    # 1. Index Confirmed FAQs from SQLite
    conn = get_connection()
    faq_rows = conn.execute("SELECT * FROM faqs WHERE status = 'Confirmed'").fetchall()
    conn.close()

    for r in faq_rows:
        ids.append(f"faq_{r['faq_id']}")
        docs.append(f"FAQ ({r['category']}): {r['question']} — {r['answer']}")
        metas.append({
            "source": r["source"],
            "last_updated": r["last_updated"],
            "doc_type": "Approved FAQ",
        })

    # 2. Index Approved PDF / TXT Rulebooks from sample_data/approved_docs
    if APPROVED_DOCS_DIR.exists():
        for file_path in sorted(APPROVED_DOCS_DIR.iterdir()):
            if file_path.suffix.lower() == ".pdf":
                reader = PdfReader(str(file_path))
                full_text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
            elif file_path.suffix.lower() in {".txt", ".md"}:
                full_text = file_path.read_text(encoding="utf-8").strip()
            else:
                continue

            if full_text:
                chunks = [line.strip() for line in full_text.splitlines() if line.strip()]
                for idx, chunk in enumerate(chunks):
                    ids.append(f"doc_{file_path.stem}_{idx}")
                    docs.append(chunk)
                    metas.append({
                        "source": f"[SAMPLE DEMO DATA] {file_path.name}",
                        "last_updated": "2026-12-07 10:00",
                        "doc_type": "Approved Rulebook",
                    })

    if ids:
        collection.add(ids=ids, documents=docs, metadatas=metas)
    return len(ids)


def search_rag_documents(query: str, top_k: int = 3) -> dict[str, Any]:
    """Performs semantic retrieval over indexed FAQs and approved rulebooks."""
    collection = _get_collection()
    if collection.count() == 0:
        rebuild_rag_index()
        collection = _get_collection()

    if collection.count() == 0:
        return {"tool": "search_rag_documents", "found": False, "results": []}

    res = collection.query(query_texts=[query], n_results=min(top_k, collection.count()))
    hits = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        skip = {"what", "is", "are", "the", "a", "an", "for", "of", "to", "in", "on", "and", "can", "i", "there", "do", "does",
                "when", "where", "how", "colours", "2027", "event", "events", "this", "my", "will", "be",
                "who", "which", "why", "any", "have", "has", "it", "its", "you", "your", "we", "our", "with", "if", "so", "some", "that", "please"}
        shared = (set(re.findall(r"\w+", query.lower())) - skip) & set(re.findall(r"\w+", doc.lower()))
        if dist < 1.38 and shared:
            hits.append({
                "content": doc,
                "source": meta.get("source", "Approved Document"),
                "last_updated": meta.get("last_updated", ""),
                "doc_type": meta.get("doc_type", "Approved Knowledge Base"),
                "distance": round(float(dist), 4),
            })

    return {
        "tool": "search_rag_documents",
        "found": len(hits) > 0,
        "count": len(hits),
        "results": hits,
    }
