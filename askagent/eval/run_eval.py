"""Part D: compare V1 (LLM alone), V2 (AskAgent) and V3 (AskAgent + Corrective RAG).

    python eval/run_eval.py                     # all versions, all questions
    python eval/run_eval.py --versions V2 --limit 5

Writes eval/results/<version>.jsonl (one line per question, cached: re-running skips
questions already answered, which saves Groq quota) and eval/results/summary.csv.

Metrics:
- recall@k: share of questions with a source document whose reference doc_id was retrieved
- correctness, faithfulness: LLM judge, 1-5 (eval/judge.py)
- tool accuracy: tool result equals expected_tool_result (numbers within 0.01)
- refusal accuracy: unanswerable questions answered with "do not cover"
TODO (yours): bar chart, the 10-question human check of the judge, 3 failure cases.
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
from askagent.graph import ask  # noqa: E402
from askagent.llm import get_llm  # noqa: E402
from judge import judge  # noqa: E402

RESULTS = ROOT / "eval" / "results"
V1_PROMPT = ("You are an assistant for FAST-NUCES students. Answer the question from your own knowledge in "
             "1 to 5 sentences. If you do not know, reply exactly: \"" + NOT_COVERED + "\"")


def run_one(version: str, row: dict) -> dict:
    t0 = time.time()
    if version == "V1":
        answer = get_llm().text("answer", V1_PROMPT, f"Question: {row['question']}")
        state = {"answer": answer, "chunks": [], "tool_results": [], "route": "llm_only"}
    else:
        state = ask(row["question"], use_crag=(version == "V3"))
    return {"q_id": row["q_id"], "version": version, "question": row["question"], "type": row["type"],
            "answer": state["answer"], "route": state.get("route"),
            "retrieved_doc_ids": [c["doc_id"] for c in state.get("chunks", [])],
            "tool_results": state.get("tool_results", []), "retries": state.get("retries", 0),
            "context": format_context(state) if version != "V1" else "", "seconds": round(time.time() - t0, 1),
            "trace": state.get("trace", [])}


def tool_correct(rec: dict, expected: str) -> bool | None:
    if not expected:
        return None
    for r in rec["tool_results"]:
        res = r.get("result", {})
        for v in res.values() if isinstance(res, dict) else [res]:
            if str(v).lower() == expected.lower():
                return True
            try:
                if abs(float(v) - float(expected)) < 0.01:
                    return True
            except (TypeError, ValueError):
                pass
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--versions", nargs="+", default=["V1", "V2", "V3"])
    p.add_argument("--testset", default=str(ROOT / "data" / "testset" / "testset.csv"))
    p.add_argument("--limit", type=int)
    p.add_argument("--no-judge", action="store_true")
    a = p.parse_args()
    rows = list(csv.DictReader(open(a.testset, encoding="utf-8")))[: a.limit]
    RESULTS.mkdir(parents=True, exist_ok=True)
    summary = []
    for version in a.versions:
        path = RESULTS / f"{version}.jsonl"
        done = {json.loads(l)["q_id"]: json.loads(l) for l in path.open()} if path.exists() else {}
        for row in rows:
            if row["q_id"] in done:
                continue
            rec = run_one(version, row)
            if not a.no_judge:
                rec.update(judge(row["question"], row["reference_answer"], rec["answer"], rec["context"]))
            done[row["q_id"]] = rec
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
            print(f"{version} {row['q_id']}: {rec['answer'][:80]!r}")
        recs = [done[r["q_id"]] for r in rows if r["q_id"] in done]
        by_id = {r["q_id"]: r for r in rows}
        with_src = [r for r in recs if by_id[r["q_id"]]["source_doc_ids"]]
        hits = [any(d in r["retrieved_doc_ids"] for d in by_id[r["q_id"]]["source_doc_ids"].split(";")) for r in with_src]
        tools = [tool_correct(r, by_id[r["q_id"]]["expected_tool_result"]) for r in recs]
        tools = [t for t in tools if t is not None]
        unans = [r for r in recs if r["type"] == "unanswerable"]
        mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None  # noqa: E731
        summary.append({
            "version": version, "n": len(recs),
            "recall@k": mean(hits) if version != "V1" else None,
            "correctness": mean([r["correctness"] for r in recs if r.get("correctness")]),
            "faithfulness": mean([r["faithfulness"] for r in recs if r.get("faithfulness")]),
            "tool_accuracy": mean(tools),
            "refusal_accuracy": mean(["do not cover" in r["answer"].lower() for r in unans]),
            "mean_retries": mean([r["retries"] for r in recs]),
            "mean_seconds": mean([r["seconds"] for r in recs]),
        })
    with (RESULTS / "summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    for s in summary:
        print(s)


if __name__ == "__main__":
    main()
