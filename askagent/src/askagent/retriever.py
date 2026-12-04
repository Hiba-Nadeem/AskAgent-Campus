"""Search the Chroma index. Returns plain dicts so they drop straight into the graph state."""
from .config import settings
from .ingest import get_collection, get_embedder

_collection = None


def retrieve(query: str, k: int = None) -> list[dict]:
    global _collection
    if _collection is None:
        collection = get_collection()
        if collection.count() == 0:
            raise RuntimeError("The vector store is empty. Run:  python -m askagent.ingest")
        _collection = collection
    k = k or settings.top_k
    vec = get_embedder().encode([query])[0].tolist()
    res = _collection.query(query_embeddings=[vec], n_results=k)
    out = []
    for cid, text, meta, dist in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]):
        out.append({"chunk_id": cid, "text": text, "score": round(1 - dist, 4), **meta})
    return out
