"""Answer + Verifier Agent.

answer_node   writes a cited answer from the chunks and tool results.
verifier_node checks the answer against them. If it is not supported, the graph sends the
question back to the Retrieval Agent with feedback, at most MAX_RETRIES times.
finalize_node runs when retries are used up and the answer is still unsupported.
"""
import json
import re

from ..config import settings
from ..llm import get_llm
from . import prompts
from .state import AgentState

NOT_COVERED = "The documents do not cover this."


def format_context(state: AgentState) -> str:
    parts = []
    for i, c in enumerate(state.get("chunks", []), 1):
        heading = f" / {c['heading']}" if c.get("heading") else ""
        parts.append(f"[{i}] ({c['title']}{heading}; dated {c['document_date']})\n{c['text']}")
    for i, r in enumerate(state.get("tool_results", []), 1):
        body = r.get("result", {"error": r.get("error")})
        parts.append(f"[T{i}] {r['tool']}({json.dumps(r['args'])}) = {json.dumps(body)}")
    return "\n\n".join(parts) if parts else "(no sources)"


def answer_node(state: AgentState) -> dict:
    user = f"Sources:\n{format_context(state)}\n\nQuestion: {state['question']}"
    answer = get_llm().text("answer", prompts.ANSWER, user)
    return {"answer": clean_citations(answer), "trace": state.get("trace", []) + [f"answer: {answer[:120]}"]}


# characters gpt-oss puts in citations: full-width brackets, zero-width space, narrow no-break space
_CITE_FIXES = {chr(0x3010): "[", chr(0x3011): "]", chr(0x200B): "", chr(0x202F): " "}


def clean_citations(answer: str) -> str:
    """gpt-oss sometimes writes citations with full-width brackets, spaces or invisible characters; make them [T1]."""
    for bad, good in _CITE_FIXES.items():
        answer = answer.replace(bad, good)
    return re.sub(r"\[\s*(T?\d+)\s*\]", lambda m: f"[{m.group(1)}]", answer)


def verifier_node(state: AgentState) -> dict:
    user = (f"Sources:\n{format_context(state)}\n\nQuestion: {state['question']}\n\n"
            f"Answer to check:\n{state['answer']}")
    verdict = get_llm().json("verify", prompts.VERIFY, user, fast=True)
    verdict.setdefault("supported", False)
    out = {"verdict": verdict, "trace": state.get("trace", []) + [f"verifier: supported={verdict['supported']}"]}
    if not verdict["supported"]:
        out["retries"] = state.get("retries", 0) + 1
        out["feedback"] = verdict.get("feedback", "")
    return out


def after_verify(state: AgentState) -> str:
    """Edge function: where to go after the verifier."""
    if state["verdict"].get("supported"):
        return "done"
    if state.get("route") == "tool":
        return "give_up"  # nothing to re-search for a pure calculation
    return "retry" if state.get("retries", 0) <= settings.max_retries else "give_up"


def finalize_node(state: AgentState) -> dict:
    claims = state["verdict"].get("unsupported_claims", [])
    note = (f"{state['answer']}\n\nNote: parts of this answer could not be verified against the documents"
            + (f" ({'; '.join(claims)})." if claims else "."))
    if not state.get("chunks") and not state.get("tool_results"):
        note = NOT_COVERED
    return {"answer": note, "trace": state.get("trace", []) + ["finalize: retries used up"]}
