"""Part D: compare V1 (LLM alone), V2 (AskAgent) and V3 (AskAgent + Corrective RAG).

    python eval/run_eval.py                     # all versions, all questions
    python eval/run_eval.py --versions V2 --limit 5
    python eval/run_eval.py --summary-only      # recompute summary.csv from saved answers

Writes eval/results/<version>.jsonl (one line per question, cached: re-running skips
questions already answered, which saves Groq quota) and eval/results/summary.csv.
Then: python eval/plot_results.py, python eval/human_check.py, python eval/failures.py

Metrics:
- recall@k: share of questions with a reference source whose source doc_id is in the FIRST top-k search
  (over questions where retrieval ran; tool-only routes skip retrieval by design)
- context recall: the same, but over the chunks finally shown to the Answer Agent (after CRAG filtering)
- correctness, faithfulness: LLM judge, 1-5 (eval/judge.py). V1 has no sources, so no faithfulness.
- tool accuracy: the tool's main value (tools.primary_value) equals expected_tool_result (numbers within 0.01)
- refusal accuracy: unanswerable questions answered with "do not cover"
- false refusals: answerable questions wrongly answered with "do not cover"
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))

from askagent.agents.answer_agent import NOT_COVERED, format_context  # noqa: E402
from askagent.tools import primary_value  # noqa: E402

RESULTS = ROOT / "eval" / "results"
TESTSET = ROOT / "data" / "testset" / "testset.csv"
V1_PROMPT = ("You are an assistant for FAST-NUCES students. Answer the question from your own knowledge in "
             "1 to 5 sentences. If you do not know, reply exactly: \"" + NOT_COVERED + "\"")


def run_one(version: str, row: dict) -> dict:
    from askagent.graph import ask
    from askagent.llm import get_llm
    t0 = time.time()
    if version == "V1":
        answer = get_llm().text("answer", V1_PROMPT, f"Question: {row['question']}")
        state = {"answer": answer, "chunks": [], "tool_results": [], "route": "llm_only"}
    else:
        state = ask(row["question"], use_crag=(version == "V3"))
    return {"q_id": row["q_id"], "version": version, "question": row["question"], "type": row["type"],
            "answer": state["answer"], "route": state.get("route"),
            "first_retrieval": state.get("first_retrieval", []),
            "retrieved_doc_ids": [c["doc_id"] for c in state.get("chunks", [])],
            "tool_results": state.get("tool_results", []), "retries": state.get("retries", 0),
            "crag_action": state.get("crag_action"), "crag_requeries": state.get("crag_requeries", 0),
            "verified": state.get("verdict", {}).get("supported"),
            "context": format_context(state) if version != "V1" else "", "seconds": round(time.time() - t0, 1),
            "trace": state.get("trace", [])}


def tool_correct(rec: dict, row: dict) -> bool | None:
    """None when the question has no expected tool result."""
    expected = row["expected_tool_result"]
    if not expected:
        return None
    for r in rec["tool_results"]:
        if r.get("tool") != row["tool_name"] or "result" not in r:
            continue
        got = primary_value(r["tool"], r["result"])
        if str(got).lower() == expected.lower():
            return True
        try:
            if abs(float(got) - float(expected)) < 0.01:
                return True
        except (TypeError, ValueError):
            pass
    return False


def refused(answer: str) -> bool:
    a = answer.lower()
    return "do not cover" in a or "don't cover" in a or "does not cover" in a


def summarise(version: str, recs: list[dict], rows: list[dict]) -> dict:
    by_id = {r["q_id"]: r for r in rows}
    mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None  # noqa: E731
    # recall is measured where retrieval ran: a tool-only route skips retrieval by design, which is not a retrieval miss
    with_src = [r for r in recs if by_id[r["q_id"]]["source_doc_ids"] and r["first_retrieval"]]
    hit = lambda docs, r: any(d in docs for d in by_id[r["q_id"]]["source_doc_ids"].split(";"))  # noqa: E731
    tools = [t for t in (tool_correct(r, by_id[r["q_id"]]) for r in recs) if t is not None]
    unans = [r for r in recs if r["type"] == "unanswerable"]
    answerable = [r for r in recs if r["type"] != "unanswerable"]
    return {
        "version": version, "n": len(recs),
        "retrieval_ran": len([r for r in recs if r["first_retrieval"]]) if version != "V1" else None,
        "recall@k": mean([hit(r["first_retrieval"], r) for r in with_src]) if version != "V1" else None,
        "context_recall": mean([hit(r["retrieved_doc_ids"], r) for r in with_src]) if version != "V1" else None,
        "correctness": mean([r["correctness"] for r in recs if r.get("correctness")]),
        "faithfulness": mean([r["faithfulness"] for r in recs if r.get("faithfulness")]) if version != "V1" else None,
        "tool_accuracy": mean(tools) if version != "V1" else None,  # V1 has no tools
        "refusal_accuracy": mean([refused(r["answer"]) for r in unans]),
        "false_refusals": sum(refused(r["answer"]) for r in answerable),
        "mean_retries": mean([r["retries"] for r in recs]),
        "crag_requeries": sum(r.get("crag_requeries") or 0 for r in recs) if version == "V3" else None,
        "mean_seconds": mean([r["seconds"] for r in recs]),
    }


def load(version: str) -> dict:
    path = RESULTS / f"{version}.jsonl"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return {(rec := json.loads(line))["q_id"]: rec for line in f if line.strip()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--versions", nargs="+", default=["V1", "V2", "V3"])
    p.add_argument("--testset", default=str(TESTSET))
    p.add_argument("--limit", type=int)
    p.add_argument("--no-judge", action="store_true")
    p.add_argument("--summary-only", action="store_true", help="do not run anything, just recompute the summary")
    p.add_argument("--sleep", type=float, default=0.0, help="seconds to wait between questions (free-tier rate limits)")
    a = p.parse_args()
    with open(a.testset, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))[: a.limit]
    RESULTS.mkdir(parents=True, exist_ok=True)
    summary = []
    for version in a.versions:
        path = RESULTS / f"{version}.jsonl"
        done = load(version)
        for row in rows:
            if a.summary_only or row["q_id"] in done:
                continue
            rec = run_one(version, row)
            if not a.no_judge:
                from judge import judge
                rec.update(judge(row["question"], row["reference_answer"], rec["answer"], rec["context"],
                                 has_sources=version != "V1"))
            done[row["q_id"]] = rec
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            print(f"{version} {row['q_id']}: {rec['answer'][:80]!r}", flush=True)
            time.sleep(a.sleep)
        recs = [done[r["q_id"]] for r in rows if r["q_id"] in done]
        if recs:
            summary.append(summarise(version, recs, rows))
    if not summary:
        print("No results yet.")
        return
    with (RESULTS / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    for s in summary:
        print(s)


if __name__ == "__main__":
    main()
