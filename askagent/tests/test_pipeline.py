"""Chunking, indexing and the full graph, offline (mock LLM + hash embedder)."""
import pytest

from askagent.config import settings
from askagent.ingest import build_index, chunk_document, load_documents


def test_corpus_has_at_least_30_documents():
    assert len(list(load_documents())) >= 30


def test_chunks_respect_size_and_keep_headings():
    for row, body in load_documents():
        for c in chunk_document(row, body):
            assert len(c.text.split()) <= settings.chunk_words + settings.chunk_overlap_words + 60
            assert c.doc_id == row["doc_id"]
    row, body = next((r, b) for r, b in load_documents() if r["doc_id"] == "ar2026_ch04_registration")
    withdrawal = [c for c in chunk_document(row, body) if "4.25" in c.text]
    assert withdrawal and "Withdrawal" in withdrawal[0].heading


@pytest.fixture(scope="module")
def index():
    return build_index(verbose=False)


def test_index_and_retrieve(index):
    from askagent.retriever import retrieve
    assert index > 100
    hits = retrieve("deadline to withdraw from a course makeup week", k=4)
    assert len(hits) == 4 and all("doc_id" in h for h in hits)


@pytest.mark.parametrize("question,route", [
    ("What is the minimum CGPA to avoid academic warning?", "docs"),
    ("I got a in a 3 credit course and b in a 3 credit course. What is my SGPA?", "tool"),
    ("Can I still withdraw from a course on 2026-12-09?", "both"),
    ("What is the weather in Lahore today?", "out_of_scope"),
])
def test_graph_routes_end_to_end(index, question, route):
    from askagent.graph import ask
    state = ask(question)
    assert state["route"] == route
    assert state["answer"]
    if route in ("tool", "both"):
        assert state["tool_results"] and "error" not in state["tool_results"][0]
    if route in ("docs", "both"):
        assert state["chunks"]


def test_graph_with_crag_runs(index):
    from askagent.graph import ask
    state = ask("What is the minimum CGPA to avoid academic warning?", use_crag=True)
    assert state["chunk_grades"] and state["answer"]
