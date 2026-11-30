"""Part B: the AskAgent graph in LangGraph.

    START -> router --docs--------------------------> retrieval -> [crag] -> answer -> verifier
                    --tool---------> tools -------------------------------->  answer
                    --both---------> tools -> retrieval
                    --out_of_scope-> decline -> END
    verifier --supported--> END
             --not supported, retries left--> retrieval (with feedback, larger k)
             --retries used up--> finalize -> END

Draw it for the report:  python -m askagent.graph --draw docs/graph.png
"""
import argparse

from langgraph.graph import END, START, StateGraph

from .agents.answer_agent import after_verify, answer_node, finalize_node, verifier_node
from .agents.retrieval_agent import retrieval_node
from .agents.router import decline_node, router_node
from .agents.state import AgentState
from .agents.tool_agent import tool_node
from .config import settings


def build_graph(use_crag: bool = None):
    use_crag = settings.use_crag if use_crag is None else use_crag
    g = StateGraph(AgentState)
    g.add_node("router", router_node)
    g.add_node("decline", decline_node)
    g.add_node("tools", tool_node)
    g.add_node("retrieval", retrieval_node)
    g.add_node("answer", answer_node)
    g.add_node("verifier", verifier_node)
    g.add_node("finalize", finalize_node)

    g.add_edge(START, "router")
    g.add_conditional_edges("router", lambda s: s["route"],
                            {"docs": "retrieval", "tool": "tools", "both": "tools", "out_of_scope": "decline"})
    g.add_conditional_edges("tools", lambda s: "retrieval" if s["route"] == "both" else "answer",
                            {"retrieval": "retrieval", "answer": "answer"})
    if use_crag:
        from .extensions.crag import crag_node
        g.add_node("crag", crag_node)
        g.add_edge("retrieval", "crag")
        g.add_edge("crag", "answer")
    else:
        g.add_edge("retrieval", "answer")
    g.add_edge("answer", "verifier")
    g.add_conditional_edges("verifier", after_verify, {"done": END, "retry": "retrieval", "give_up": "finalize"})
    g.add_edge("finalize", END)
    g.add_edge("decline", END)
    return g.compile()


def ask(question: str, use_crag: bool = None) -> dict:
    """Run one question through the graph and return the final state."""
    return build_graph(use_crag).invoke({"question": question, "trace": []},
                                        config={"recursion_limit": 25})


def draw(path: str, use_crag: bool = None):
    graph = build_graph(use_crag).get_graph()
    try:
        png = graph.draw_mermaid_png()  # uses the mermaid.ink web service
        with open(path, "wb") as f:
            f.write(png)
        print(f"Saved {path}")
    except Exception as e:
        mmd = path.rsplit(".", 1)[0] + ".mmd"
        with open(mmd, "w") as f:
            f.write(graph.draw_mermaid())
        print(f"PNG rendering failed ({e}). Saved Mermaid source to {mmd}; paste it into https://mermaid.live")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--draw", default="docs/graph.png")
    p.add_argument("--crag", action="store_true")
    a = p.parse_args()
    draw(a.draw, use_crag=a.crag or None)
