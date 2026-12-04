"""Corrective RAG with a bounded second search over the campus corpus."""
from ..agents.retrieval_agent import rewrite_query
from ..agents.state import AgentState
from ..config import settings
from ..llm import get_llm
from ..retriever import retrieve

GRADER = """Grade whether a retrieved passage helps answer a question about FAST-NUCES.
Return JSON: {"grade": "correct" | "ambiguous" | "incorrect"}.
Correct: directly supports the answer, including the requested campus, programme and period.
Ambiguous: offers useful partial evidence or leaves applicability unclear.
Incorrect: irrelevant or clearly outside the requested scope."""


def grade_chunk(question: str, chunk: dict) -> str:
    passage = f"{chunk.get('title', '')} / {chunk.get('heading', '')} ({chunk.get('document_date', '')})\n{chunk['text']}"
    out = get_llm().json("crag_grade", GRADER, f"Question: {question}\n\nPassage:\n{passage}", fast=True)
    grade = str(out.get("grade", "ambiguous")).strip().lower()
    return grade if grade in ("correct", "ambiguous", "incorrect") else "ambiguous"


def crag_node(state: AgentState) -> dict:
    question = state["question"]
    chunks = state.get("chunks", [])
    grades = [grade_chunk(question, chunk) for chunk in chunks]
    trace = state.get("trace", [])
    if "correct" in grades:
        kept = [chunk for chunk, grade in zip(chunks, grades) if grade == "correct"]
        return {"chunks": kept, "chunk_grades": grades,
                "trace": trace + [f"crag: correct grades={grades}, kept={len(kept)}"]}

    partial = {chunk["chunk_id"]: chunk for chunk, grade in zip(chunks, grades) if grade == "ambiguous"}
    action = "ambiguous" if partial else "incorrect"
    seen = {chunk["chunk_id"] for chunk in chunks}
    query = rewrite_query(
        question, state.get("search_query", ""),
        f"{state.get('feedback', '')} Corrective retrieval found {action} evidence only. "
        "Try alternate handbook terminology and search for missing dates, rules or programme details.",
    )
    k = settings.top_k + 2 * state.get("retries", 0) + 2
    direct = {}
    for chunk in retrieve(query, k):
        cid = chunk["chunk_id"]
        if cid in seen:
            continue
        seen.add(cid)
        grade = grade_chunk(question, chunk)
        if grade == "correct":
            direct[cid] = chunk
        elif grade == "ambiguous":
            partial[cid] = chunk

    kept = list(direct.values()) + list(partial.values())
    return {"chunks": kept, "chunk_grades": grades, "search_query": query,
            "crag_requeries": state.get("crag_requeries", 0) + 1,
            "trace": trace + [f"crag: {action} grades={grades}, re-query k={k} query={query!r}, "
                              f"kept={len(kept)}"]}
