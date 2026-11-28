"""Embeddings + Chroma vector store."""
import chromadb

from app import config

_model = None
_collection = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(config.EMBED_MODEL)
    return _model


def embed(texts: list[str]) -> list[list[float]]:
    return _get_model().encode(texts, normalize_embeddings=True).tolist()


def _get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=config.CHROMA_DIR)
        _collection = client.get_or_create_collection(
            "docs", metadata={"hnsw:space": "cosine"}  # distance = 1 - cosine similarity
        )
    return _collection


def add_chunks(chunks: list[dict], session: str | None = None) -> int:
    """`session` isolates each visitor's documents (used by the public Streamlit demo)."""
    col = _get_collection()
    sid = session or ""
    # upsert: re-uploading the same file replaces chunks instead of crashing on duplicate IDs
    col.upsert(
        ids=[f"{sid}::{c['source']}::p{c['page']}::{i}" for i, c in enumerate(chunks)],
        documents=[c["text"] for c in chunks],
        embeddings=embed([c["text"] for c in chunks]),
        metadatas=[
            {"source": c["source"], "page": c["page"], "session": sid} for c in chunks
        ],
    )
    return len(chunks)


def search(question: str, k: int = config.TOP_K, session: str | None = None) -> list[dict]:
    col = _get_collection()
    if col.count() == 0:
        return []
    kwargs = {"where": {"session": session}} if session else {}
    res = col.query(
        query_embeddings=embed([question]), n_results=min(k, col.count()), **kwargs
    )
    return [
        {"text": doc, "source": meta["source"], "page": meta["page"], "distance": dist}
        for doc, meta, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0]
        )
    ]


def list_documents(session: str | None = None) -> list[str]:
    col = _get_collection()
    if col.count() == 0:
        return []
    kwargs = {"where": {"session": session}} if session else {}
    metas = col.get(include=["metadatas"], **kwargs)["metadatas"]
    return sorted({m["source"] for m in metas})


def clear_session(session: str) -> None:
    _get_collection().delete(where={"session": session})


def delete_document(source: str) -> None:
    _get_collection().delete(where={"source": source})


def clear_all() -> None:
    global _collection
    client = chromadb.PersistentClient(path=config.CHROMA_DIR)
    try:
        client.delete_collection("docs")
    except Exception:
        pass
    _collection = None
