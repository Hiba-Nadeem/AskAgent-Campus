"""Part A: chunk the corpus, embed the chunks, store them in Chroma.

Run:  python -m askagent.ingest            (rebuilds the index from data/corpus)

Chunking is structure-aware: a document is split into blocks (paragraphs, list items,
table rows), and blocks are packed into chunks of about `chunk_words` words with
`chunk_overlap_words` of overlap. Each chunk remembers the nearest "### " heading and is
embedded together with its document title and heading, so a chunk such as
"4.25 The deadline to withdraw ..." still carries "Chapter 4: Registration / Withdrawal
from a Course" as context.
"""
import csv
import hashlib
import re
from dataclasses import dataclass, field

import numpy as np

from .config import settings


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    text: str            # chunk body shown to the LLM
    title: str
    heading: str
    source_url: str
    document_date: str
    chunk_index: int
    metadata: dict = field(default_factory=dict)

    def embed_text(self) -> str:
        return f"{self.title}\n{self.heading}\n{self.text}".strip()


# ---------------------------------------------------------------- loading

def load_documents():
    """Yield (metadata_row, body) for every document listed in metadata.csv."""
    with open(settings.metadata_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            text = (settings.corpus_dir.parent.parent / row["file_path"]).read_text(encoding="utf-8")
            # drop the "# Title" and "Source: ..." lines; title/source live in metadata
            body = text.split("\n\n", 2)[2] if text.startswith("# ") else text
            yield row, body


# ---------------------------------------------------------------- chunking

def split_blocks(body: str):
    """Split Markdown into (heading, block) pairs. Table rows stay together with their header row."""
    heading = ""
    for para in re.split(r"\n\s*\n", body):
        para = para.strip()
        if not para:
            continue
        if para.startswith("### ") or para.startswith("#### "):
            first, _, rest = para.partition("\n")  # "#### Semester 1" may be followed by its course list
            heading = first.lstrip("#").strip()
            if rest.strip():
                # keep sub-labels such as "Semester 2" in the text too, so the LLM sees which list is which
                yield heading, (f"{heading}:\n{rest.strip()}" if para.startswith("#### ") else rest.strip())
            continue
        yield heading, para


def _split_long(block: str, limit: int):
    """A single block longer than the limit is cut at sentence (or row) boundaries."""
    parts = block.split("\n") if "\n" in block else re.split(r"(?<=[.;:])\s+", block)
    cur = []
    for p in parts:
        if cur and len(" ".join(cur + [p]).split()) > limit:
            yield ("\n" if "\n" in block else " ").join(cur)
            cur = []
        cur.append(p)
    if cur:
        yield ("\n" if "\n" in block else " ").join(cur)


def chunk_document(row: dict, body: str, size: int = None, overlap: int = None):
    size = size or settings.chunk_words
    overlap = overlap or settings.chunk_overlap_words
    pieces = []
    for heading, block in split_blocks(body):
        for part in (_split_long(block, size) if len(block.split()) > size else [block]):
            pieces.append((heading, part))

    chunks, cur = [], []

    def flush():
        if cur:
            text = "\n\n".join(p for _, p in cur)
            # every heading the chunk's blocks sit under, in order, e.g. "Freezing of Semester / Adding or Dropping"
            headings = list(dict.fromkeys(h for h, _ in cur if h))
            cur_heading = " / ".join(headings)
            i = len(chunks)
            chunks.append(Chunk(
                chunk_id=f"{row['doc_id']}::{i:03d}", doc_id=row["doc_id"], text=text, title=row["title"],
                heading=cur_heading, source_url=row["source_url"], document_date=row["document_date"],
                chunk_index=i))

    for heading, part in pieces:
        n_words = len(" ".join(p for _, p in cur).split())
        if cur and n_words + len(part.split()) > size:
            flush()
            # overlap: carry the last blocks (up to `overlap` words) into the next chunk
            carry, words = [], 0
            for h, p in reversed(cur):
                if words + len(p.split()) > overlap or words + len(p.split()) + len(part.split()) > size:
                    break
                carry.insert(0, (h, p))
                words += len(p.split())
            cur = carry
        cur.append((heading, part))
    flush()
    return _merge_small(chunks, size)


def _merge_small(chunks, size, min_words=40):
    """Fold tiny leftover chunks (for example the last line of a list) into the chunk before them."""
    merged = []
    for c in chunks:
        if merged and len(c.text.split()) < min_words and len(merged[-1].text.split()) + len(c.text.split()) <= size + 30:
            prev = merged[-1]
            prev.text = f"{prev.text}\n\n{c.text}"
            prev.heading = " / ".join(dict.fromkeys(h for h in prev.heading.split(" / ") + c.heading.split(" / ") if h))
        else:
            merged.append(c)
    if (len(merged) > 1 and len(merged[0].text.split()) < min_words
            and len(merged[0].text.split()) + len(merged[1].text.split()) <= size + 30):  # tiny first chunk joins the next
        first, nxt = merged[0], merged[1]
        nxt.text = f"{first.text}\n\n{nxt.text}"
        nxt.heading = " / ".join(dict.fromkeys(h for h in first.heading.split(" / ") + nxt.heading.split(" / ") if h))
        merged = merged[1:]
    for i, c in enumerate(merged):  # renumber after merging
        c.chunk_index = i
        c.chunk_id = f"{c.doc_id}::{i:03d}"
    return merged


# ---------------------------------------------------------------- embedding

class HashEmbedder:
    """Deterministic bag-of-words hashing embedder. Offline tests only, not for real retrieval."""
    dim = 384

    def encode(self, texts):
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in re.findall(r"[a-z0-9]+", t.lower()):
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.maximum(norms, 1e-9)


class MiniLMEmbedder:
    def __init__(self):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(settings.embed_model)

    def encode(self, texts):
        return self.model.encode(list(texts), normalize_embeddings=True, batch_size=64, show_progress_bar=False)


_embedder = None


def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = HashEmbedder() if settings.embed_backend == "hash" else MiniLMEmbedder()
    return _embedder


# ---------------------------------------------------------------- vector store

def get_collection(reset: bool = False):
    import chromadb
    client = chromadb.PersistentClient(path=str(settings.chroma_dir))
    if reset:
        try:
            client.delete_collection(settings.collection)
        except Exception:
            pass
    return client.get_or_create_collection(settings.collection, metadata={"hnsw:space": "cosine"})


def build_index(verbose: bool = True):
    chunks = [c for row, body in load_documents() for c in chunk_document(row, body)]
    vectors = get_embedder().encode([c.embed_text() for c in chunks])
    col = get_collection(reset=True)
    for i in range(0, len(chunks), 256):
        batch = chunks[i:i + 256]
        col.add(
            ids=[c.chunk_id for c in batch],
            embeddings=[v.tolist() for v in vectors[i:i + 256]],
            documents=[c.text for c in batch],
            metadatas=[{"doc_id": c.doc_id, "title": c.title, "heading": c.heading, "source_url": c.source_url,
                        "document_date": c.document_date, "chunk_index": c.chunk_index} for c in batch],
        )
    if verbose:
        sizes = [len(c.text.split()) for c in chunks]
        print(f"Indexed {len(chunks)} chunks from {len({c.doc_id for c in chunks})} documents "
              f"(words per chunk: min {min(sizes)}, mean {sum(sizes) // len(sizes)}, max {max(sizes)}) "
              f"into {settings.chroma_dir}")
    return len(chunks)


if __name__ == "__main__":
    build_index()
