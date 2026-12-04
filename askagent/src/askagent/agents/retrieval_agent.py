"""Retrieval Agent: rewrites the question into a search query and retrieves chunks.

On a retry (the Verifier rejected the answer) the verifier's feedback is added to the
rewrite prompt and k grows, so the second search looks wider and for what was missing.
"""
from ..config import settings
from ..llm import get_llm
from ..retriever import retrieve
from . import prompts
from .state import AgentState


def rewrite_query(question: str, previous_query: str = "", feedback: str = "") -> str:
    user = f"Question: {question}"
    if feedback:
        user += f"\nFeedback from the failed check: {feedback}\nPrevious query: {previous_query}"
    return get_llm().json("rewrite", prompts.REWRITE, user, fast=True).get("query") or question


def retrieval_node(state: AgentState) -> dict:
    retries = state.get("retries", 0)
    query = rewrite_query(state["question"], state.get("search_query", ""), state.get("feedback", ""))
    k = settings.top_k + 2 * retries
    chunks = retrieve(query, k)
    docs = ", ".join(f"{c['doc_id']}({c['score']})" for c in chunks)
    return {"search_query": query, "chunks": chunks,
            "trace": state.get("trace", []) + [f"retrieval (try {retries + 1}, k={k}) query={query!r} -> {docs}"]}
