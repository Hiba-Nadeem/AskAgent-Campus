"""Tool Agent: extracts arguments from the question and runs the Track 1 tools."""
from datetime import date

from ..llm import get_llm
from ..tools import TOOL_DESCRIPTIONS, TOOLS
from . import prompts
from .state import AgentState


def tool_node(state: AgentState) -> dict:
    system = prompts.TOOL_ARGS.format(tools=TOOL_DESCRIPTIONS, today=date.today().isoformat())
    calls = get_llm().json("tool_args", system, f"Question: {state['question']}").get("calls", [])
    results = []
    for call in calls:
        name, args = call.get("tool"), call.get("args", {})
        if name not in TOOLS:
            results.append({"tool": name, "args": args, "error": f"unknown tool {name!r}"})
            continue
        try:
            results.append({"tool": name, "args": args, "result": TOOLS[name](args)})
        except Exception as e:  # bad arguments from the LLM: report, do not crash the graph
            results.append({"tool": name, "args": args, "error": str(e)})
    summary = "; ".join(f"{r['tool']} -> {r.get('result', r.get('error'))}" for r in results) or "no tool call"
    return {"tool_calls": calls, "tool_results": results,
            "trace": state.get("trace", []) + [f"tools: {summary}"]}
