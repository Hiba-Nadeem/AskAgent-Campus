"""The shared state that flows through the LangGraph graph. Every agent reads from it and
returns a dict with the keys it changes."""
from typing import Literal, TypedDict

Route = Literal["docs", "tool", "both", "out_of_scope"]


class AgentState(TypedDict, total=False):
    question: str
    route: Route
    route_reason: str
    search_query: str
    chunks: list[dict]          # retrieved chunks, in the order they are cited [1], [2], ...
    first_retrieval: list[str]  # doc_ids of the first top-k search (for recall@k in Part D)
    chunk_grades: list[str]     # Part C (Corrective RAG): one grade per chunk
    crag_action: str            # Part C: "correct" | "ambiguous" | "incorrect"
    crag_requeries: int         # Part C: how many extra searches CRAG made for this question
    tool_calls: list[dict]      # [{"tool": "cgpa", "args": {...}}]
    tool_results: list[dict]    # [{"tool": ..., "args": ..., "result": ... or "error": ...}]
    answer: str
    verdict: dict               # {"supported": bool, "unsupported_claims": [...], "feedback": str}
    retries: int
    feedback: str               # verifier feedback passed back to the Retrieval Agent
    trace: list[str]            # human-readable log of what each agent did
