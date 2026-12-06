"""Retrieval Agent: rewrites the question into a search query and retrieves chunks.

On a retry (the Verifier rejected the answer) the verifier's feedback is added to the
rewrite prompt and k grows, so the second search looks wider and for what was missing.
"""
from ..config import settings
from ..llm import get_llm
from ..retriever import retrieve
from . import prompts
from .state import AgentState


def retrieval_node(state: AgentState) -> dict:
    retries = state.get("retries", 0)
    user = f"Question: {state['question']}"
    if state.get("feedback"):
        user += f"\nFeedback from the failed check: {state['feedback']}\nPrevious query: {state.get('search_query', '')}"
    query = get_llm().json("rewrite", prompts.REWRITE, user, fast=True).get("query") or state["question"]
    k = settings.top_k + 2 * retries
    chunks = retrieve(query, k)
    docs = ", ".join(f"{c['doc_id']}({c['score']})" for c in chunks)
    out = {"search_query": query, "chunks": chunks,
           "trace": state.get("trace", []) + [f"retrieval (try {retries + 1}, k={k}) query={query!r} -> {docs}"]}
    if "first_retrieval" not in state:  # Part D recall@k is measured on the first top-k search
        out["first_retrieval"] = [c["doc_id"] for c in chunks]
    return out
