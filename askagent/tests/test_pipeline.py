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
    assert state["crag_action"] == "correct" and state["crag_requeries"] == 0


def test_crag_decide():
    from askagent.extensions.crag import decide
    assert decide(["incorrect", "correct", "ambiguous"]) == "correct"
    assert decide(["incorrect", "ambiguous"]) == "ambiguous"
    assert decide(["incorrect", "incorrect"]) == "incorrect"
    assert decide([]) == "incorrect"


def _fake_grader(monkeypatch, grade_fn):
    """Replace the grader LLM: grade_fn(chunk) -> grade."""
    from askagent.extensions import crag
    monkeypatch.setattr(crag, "grade_chunks", lambda q, chunks: [grade_fn(c) for c in chunks])
    return crag


def test_crag_correct_keeps_only_correct_chunks(index, monkeypatch):
    from askagent.retriever import retrieve
    chunks = retrieve("deadline to withdraw from a course", k=4)
    good = chunks[1]["chunk_id"]
    crag = _fake_grader(monkeypatch, lambda c: "correct" if c["chunk_id"] == good else "incorrect")
    out = crag.crag_node({"question": "withdraw deadline?", "chunks": chunks, "trace": []})
    assert out["crag_action"] == "correct" and out["crag_requeries"] == 0
    assert [c["chunk_id"] for c in out["chunks"]] == [good]


def test_crag_incorrect_requeries_and_can_end_empty(index, monkeypatch):
    from askagent.retriever import retrieve
    chunks = retrieve("deadline to withdraw from a course", k=4)
    crag = _fake_grader(monkeypatch, lambda c: "incorrect")
    out = crag.crag_node({"question": "Who is the Director of the Lahore campus?", "chunks": chunks, "trace": []})
    assert out["crag_action"] == "incorrect" and out["crag_requeries"] == 1
    assert out["chunks"] == []  # nothing useful: the answer will say the documents do not cover it


def test_crag_ambiguous_merges_without_duplicates(index, monkeypatch):
    from askagent.retriever import retrieve
    chunks = retrieve("semester freeze", k=4)
    crag = _fake_grader(monkeypatch, lambda c: "ambiguous")
    out = crag.crag_node({"question": "Can I freeze my semester?", "chunks": chunks, "trace": []})
    ids = [c["chunk_id"] for c in out["chunks"]]
    assert out["crag_action"] == "ambiguous" and out["crag_requeries"] == 1
    assert len(ids) == len(set(ids)) and len(ids) > 0
