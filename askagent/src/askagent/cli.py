"""Ask AskAgent from the terminal.

    python -m askagent.cli "Can I still withdraw from a course on 9 December 2026?"
    python -m askagent.cli --crag --trace "What is the minimum CGPA to avoid academic warning?"
"""
import argparse

from .graph import ask


def main():
    p = argparse.ArgumentParser()
    p.add_argument("question")
    p.add_argument("--crag", action="store_true", help="use the Corrective RAG extension (V3)")
    p.add_argument("--trace", action="store_true", help="print what each agent did")
    a = p.parse_args()
    state = ask(a.question, use_crag=True if a.crag else None)
    print(f"\nRoute: {state.get('route')}\n\n{state['answer']}\n")
    for i, c in enumerate(state.get("chunks", []), 1):
        print(f"[{i}] {c['title']} - {c.get('heading', '')} (score {c['score']})\n    {c['source_url']}")
    for i, r in enumerate(state.get("tool_results", []), 1):
        print(f"[T{i}] {r['tool']}: {r.get('result', r.get('error'))}")
    if a.trace:
        print("\nTrace:")
        for t in state.get("trace", []):
            print("  -", t)


if __name__ == "__main__":
    main()
