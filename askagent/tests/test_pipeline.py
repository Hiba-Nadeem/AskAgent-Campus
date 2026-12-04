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
    if route == "both":
        assert state["tool_results"][0]["result"]["date"] == "2026-12-09"


def test_mock_uses_requested_date_and_semester_year():
    from askagent.llm import MockLLM

    model = MockLLM()
    question = "Question: For Lahore Spring 2026, was a withdrawal on 18 May still within the deadline?"
    assert model.json("router", "", question)["route"] == "both"
    call = model.json("tool_args", "", question)["calls"][0]
    assert call == {"tool": "academic_date", "args": {"action": "withdraw", "on_date": "2026-05-18"}}


def test_graph_with_crag_runs(index):
    from askagent.graph import ask
    state = ask("What is the minimum CGPA to avoid academic warning?", use_crag=True)
    assert state["chunk_grades"] and state["answer"]


@pytest.mark.parametrize("grade,expected,search_count", [
    ("correct", ["original"], 0),
    ("ambiguous", ["better", "original"], 1),
    ("incorrect", ["better"], 1),
])
def test_crag_corrects_and_deduplicates(monkeypatch, grade, expected, search_count):
    from askagent.extensions import crag

    original = {"chunk_id": "original"}
    better = {"chunk_id": "better"}
    ignored = {"chunk_id": "ignored"}
    labels = {"original": grade, "better": "correct", "ignored": "incorrect"}
    searches = []
    monkeypatch.setattr(crag, "grade_chunk", lambda question, chunk: labels[chunk["chunk_id"]])
    monkeypatch.setattr(crag, "rewrite_query", lambda *args: "revised")

    def retrieve(query, k):
        searches.append((query, k))
        return [original, better, ignored, better]

    monkeypatch.setattr(crag, "retrieve", retrieve)
    result = crag.crag_node({"question": "Question", "chunks": [original, ignored], "retries": 1})
    assert [chunk["chunk_id"] for chunk in result["chunks"]] == expected
    assert result.get("crag_requeries", 0) == search_count
    assert searches == ([("revised", settings.top_k + 4)] if search_count else [])
