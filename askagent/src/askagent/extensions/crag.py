"""Part C: Corrective RAG (Yan et al., 2024), simplified. Turned on with USE_CRAG=true (V3).

Idea: grade the retrieved chunks BEFORE an answer is written (our Verifier checks AFTER).
    1. A grader LLM labels each chunk "correct", "ambiguous" or "incorrect" for the question.
    2. correct   -> keep the correct chunks, optionally only their relevant sentences
                    (the paper's "knowledge refinement").
       incorrect -> all chunks bad: rewrite the query and search again with a larger k.
                    (The paper falls back to web search here; we stay inside our corpus.)
       ambiguous -> keep the useful chunks AND add one re-query.

STARTER STATUS: the node is wired into the graph and runs, but it is a pass-through.
The TODOs are your Part C implementation. Keep the function names so the graph still works,
and log what you do in state["trace"] so failure cases are easy to explain in the report.
"""
from ..llm import get_llm
from ..agents.state import AgentState

GRADER = """You grade whether a retrieved passage helps answer a question about FAST-NUCES rules.
Return JSON: {"grade": "correct" | "ambiguous" | "incorrect", "reason": "<short>"}
correct: the passage contains information that answers the question.
ambiguous: related but not enough on its own.
incorrect: not relevant."""


def grade_chunk(question: str, chunk: dict) -> str:
    out = get_llm().json("crag_grade", GRADER, f"Question: {question}\n\nPassage:\n{chunk['text']}", fast=True)
    grade = str(out.get("grade", "ambiguous")).lower()
    return grade if grade in ("correct", "ambiguous", "incorrect") else "ambiguous"


def crag_node(state: AgentState) -> dict:
    chunks = state.get("chunks", [])
    grades = [grade_chunk(state["question"], c) for c in chunks]

    # TODO 1: decide the action from the grades (all incorrect / any correct / otherwise ambiguous).
    # TODO 2: "incorrect" -> rewrite the query (see agents/retrieval_agent.py) and call retrieve() with a larger k.
    # TODO 3: "correct"   -> keep only chunks graded correct; optional: keep only their relevant sentences.
    # TODO 4: "ambiguous" -> merge the kept chunks with the results of one re-query (drop duplicates by chunk_id).
    # TODO 5: record the action and grades in the trace, and count re-queries for Part D.
    kept = chunks  # pass-through until the TODOs are done

    return {"chunks": kept, "chunk_grades": grades,
            "trace": state.get("trace", []) + [f"crag: grades={grades} (pass-through: TODO)"]}
