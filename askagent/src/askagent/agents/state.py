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
    chunk_grades: list[str]     # grades for the input to the latest Corrective RAG pass
    crag_requeries: int
    tool_calls: list[dict]      # [{"tool": "cgpa", "args": {...}}]
    tool_results: list[dict]    # [{"tool": ..., "args": ..., "result": ... or "error": ...}]
    answer: str
    verdict: dict               # {"supported": bool, "unsupported_claims": [...], "feedback": str}
    retries: int
    feedback: str               # verifier feedback passed back to the Retrieval Agent
    trace: list[str]            # human-readable log of what each agent did
