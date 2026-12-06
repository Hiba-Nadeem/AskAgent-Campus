"""Part C: Corrective RAG (Yan et al., 2024), simplified. Turned on with USE_CRAG=true (V3).

Idea: grade the retrieved chunks BEFORE an answer is written (our Verifier checks AFTER).

    1. A grader LLM labels every retrieved chunk "correct", "ambiguous" or "incorrect"
       for the question (one call grades all chunks, to save free-tier quota).
    2. The grades decide one of three actions, as in the paper:
       correct   (at least one chunk is correct)
                 -> keep only the correct chunks. This is our version of the paper's
                    "knowledge refinement": irrelevant chunks never reach the answer prompt.
       incorrect (every chunk is incorrect)
                 -> throw the chunks away, rewrite the query and search again with a larger k.
                    The paper falls back to web search here; we stay inside our corpus,
                    because answers must cite FAST documents.
       ambiguous (no chunk is correct, but some are ambiguous)
                 -> keep the ambiguous chunks AND add the results of one re-query.
    3. Chunks found by a re-query are graded too, and incorrect ones are dropped.
       If nothing useful is left, the Answer Agent gets no chunks and says
       "The documents do not cover this." instead of answering from weak evidence.

Everything the node decides goes into state["trace"], state["crag_action"] and
state["crag_requeries"], so Part D can count re-queries and explain failure cases.
"""
from ..agents import prompts
from ..agents.state import AgentState
from ..config import settings
from ..llm import get_llm
from ..retriever import retrieve

GRADES = ("correct", "ambiguous", "incorrect")

GRADER = """You grade retrieved passages for a question about FAST-NUCES (FAST University, Pakistan) rules,
fees, programmes, the FYP process and academic calendars.
For EACH passage give one grade:
- "correct": the passage contains information that answers the question, or a key part of it.
- "ambiguous": on the right topic but not enough to answer on its own.
- "incorrect": not relevant to the question.
A passage about a different programme, semester or year than the one asked about is at most "ambiguous".
Return JSON: {"grades": ["correct" | "ambiguous" | "incorrect", ...]} with exactly one grade per passage, in order."""

REQUERY_FEEDBACK = ("The passages retrieved for the previous query did not answer the question. "
                    "Use different words or a different part of the rules, handbook, fee page or calendar.")


def grade_chunks(question: str, chunks: list[dict]) -> list[str]:
    """One grade per chunk. Anything the grader gets wrong (missing, extra, unknown label) counts as ambiguous."""
    if not chunks:
        return []
    passages = "\n\n".join(f"Passage [{i}] ({c['title']}; {c.get('heading', '')})\n{c['text']}"
                           for i, c in enumerate(chunks, 1))
    out = get_llm().json("crag_grade", GRADER, f"Question: {question}\n\n{passages}", fast=True)
    raw = out.get("grades", [])
    grades = [str(g).strip().lower() for g in raw] if isinstance(raw, list) else []
    grades = [g if g in GRADES else "ambiguous" for g in grades[:len(chunks)]]
    return grades + ["ambiguous"] * (len(chunks) - len(grades))


def decide(grades: list[str]) -> str:
    """The paper's three actions, from the chunk grades."""
    if "correct" in grades:
        return "correct"
    if not grades or all(g == "incorrect" for g in grades):
        return "incorrect"
    return "ambiguous"


def requery(state: AgentState, seen: set[str], k: int) -> tuple[str, list[dict]]:
    """Rewrite the query (as the Retrieval Agent does, with feedback) and return only chunks not seen yet."""
    user = (f"Question: {state['question']}\nFeedback from the failed check: {REQUERY_FEEDBACK}\n"
            f"Previous query: {state.get('search_query', '')}")
    query = get_llm().json("rewrite", prompts.REWRITE, user, fast=True).get("query") or state["question"]
    return query, [c for c in retrieve(query, k) if c["chunk_id"] not in seen]


def crag_node(state: AgentState) -> dict:
    question, chunks = state["question"], state.get("chunks", [])
    grades = grade_chunks(question, chunks)
    action = decide(grades)
    log = [f"crag: grades={grades} -> action={action}"]
    requeries = state.get("crag_requeries", 0)

    if action == "correct":
        kept = [c for c, g in zip(chunks, grades) if g == "correct"]
    else:
        kept = [c for c, g in zip(chunks, grades) if g == "ambiguous"]  # empty when action is "incorrect"
        # a wider search: with the same k a similar query mostly returns the chunks already graded
        k = settings.top_k + 4
        query, new = requery(state, {c["chunk_id"] for c in chunks}, k)
        requeries += 1
        new_grades = grade_chunks(question, new)
        good = [c for c, g in zip(new, new_grades) if g != "incorrect"]
        # correct chunks from the re-query go first, so they are cited as [1], [2], ...
        good.sort(key=lambda c: new_grades[new.index(c)] != "correct")
        kept = good + kept if any(g == "correct" for g in new_grades) else kept + good
        kept = kept[: settings.top_k + 2]
        log.append(f"crag: re-query {query!r} (k={k}) -> new grades={new_grades}, kept {len(kept)} chunks")
        if not kept:
            log.append("crag: no useful chunk left -> the answer will say the documents do not cover this")

    return {"chunks": kept, "chunk_grades": grades, "crag_action": action, "crag_requeries": requeries,
            "trace": state.get("trace", []) + log}
