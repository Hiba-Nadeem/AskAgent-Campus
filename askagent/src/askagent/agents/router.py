"""Router Agent: decides whether a question needs documents, a tool, both, or is out of scope."""
from ..llm import get_llm
from . import prompts
from .state import AgentState

VALID = {"docs", "tool", "both", "out_of_scope"}


def router_node(state: AgentState) -> dict:
    out = get_llm().json("router", prompts.ROUTER, f"Question: {state['question']}", fast=True)
    route = out.get("route", "docs")
    if route not in VALID:
        route = "docs"  # safe default: search the documents
    return {"route": route, "route_reason": out.get("reason", ""), "retries": 0,
            "trace": state.get("trace", []) + [f"router -> {route} ({out.get('reason', '')})"]}


def decline_node(state: AgentState) -> dict:
    text = get_llm().text("decline", prompts.DECLINE, f"Question: {state['question']}", fast=True)
    return {"answer": text, "verdict": {"supported": True, "unsupported_claims": [], "feedback": "declined"},
            "trace": state.get("trace", []) + ["decline -> out of scope"]}
