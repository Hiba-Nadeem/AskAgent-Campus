"""Part D: compare V1 (LLM alone), V2 (AskAgent) and V3 (AskAgent + Corrective RAG).

    python eval/run_eval.py                     # all versions, all questions
    python eval/run_eval.py --versions V2 --limit 5

Writes reusable per-version JSONL records and summary.csv under
eval/results/<llm-backend>-<embedding-backend>/.

Metrics:
- recall@k: share of questions with a source document whose reference doc_id was retrieved
- correctness, faithfulness: LLM judge, 1-5 (eval/judge.py)
- tool accuracy: expected named output fields match (numbers within 0.01)
- refusal accuracy: unanswerable questions answered with the prescribed refusal
Also writes a comparison chart and a CSV worksheet for the human review.
"""
import argparse
import csv
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))

from askagent.agents.answer_agent import NOT_COVERED, format_context  # noqa: E402
from askagent.llm import get_llm  # noqa: E402
from askagent.config import settings  # noqa: E402
from judge import judge  # noqa: E402

RESULTS = ROOT / "eval" / "results"
JUDGE_PROFILE = "short-json-v1"
V1_PROMPT = ("You are an assistant for FAST-NUCES students. Answer the question from your own knowledge in "
             "1 to 5 sentences. If you do not know, reply exactly: \"" + NOT_COVERED + "\"")


def run_one(version: str, row: dict) -> dict:
    t0 = time.perf_counter()
    if version == "V1":
        answer = get_llm().text("answer", V1_PROMPT, f"Question: {row['question']}")
        state = {"answer": answer, "chunks": [], "tool_results": [], "route": "llm_only"}
    else:
        from askagent.graph import ask

        state = ask(row["question"], use_crag=(version == "V3"))
    return {"q_id": row["q_id"], "version": version, "question": row["question"], "type": row["type"],
            "answer": state["answer"], "route": state.get("route"),
            "retrieved_doc_ids": [c["doc_id"] for c in state.get("chunks", [])],
            "tool_results": state.get("tool_results", []), "retries": state.get("retries", 0),
            "crag_requeries": state.get("crag_requeries", 0),
            "context": format_context(state) if version != "V1" else "",
            "seconds": round(time.perf_counter() - t0, 3),
            "trace": state.get("trace", [])}


def output_matches(actual, expected) -> bool:
    if isinstance(expected, bool):
        return actual is expected
    if isinstance(expected, (int, float)):
        return type(actual) in (int, float) and abs(actual - expected) < 0.01
    return actual == expected


def tool_correct(rec: dict, expected: str, tool_name: str) -> bool | None:
    if not expected:
        return None
    try:
        target = json.loads(expected)
    except ValueError:
        target = expected
    for r in rec["tool_results"]:
        if r.get("tool") != tool_name:
            continue
        res = r.get("result", {})
        if isinstance(target, dict):
            if all(key in res and output_matches(res[key], value) for key, value in target.items()):
                return True
        elif any(output_matches(value, target) or str(value).lower() == expected.lower()
                 for value in res.values()):
            return True
    return False


def write_chart(summary: list[dict], path: Path) -> None:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    figure = Figure(figsize=(10, 6), layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.add_subplot()
    metrics = {"recall@k": "Source hit rate", "tool_accuracy": "Tool accuracy",
               "refusal_accuracy": "Refusal accuracy", "correctness": "Correctness / 5",
               "faithfulness": "Faithfulness / 5"}
    width = 0.75 / len(summary)
    for i, record in enumerate(summary):
        values = [record[m] / (5 if m in ("correctness", "faithfulness") else 1)
                  if record[m] is not None else float("nan") for m in metrics]
        axes.bar([j + (i - (len(summary) - 1) / 2) * width for j in range(len(metrics))],
                 values, width, label=record["version"])
    axes.set_xticks(range(len(metrics)), list(metrics.values()))
    axes.set_ylim(0, 1.05)
    axes.set_title(f"AskAgent evaluation ({settings.llm_backend} / {settings.embed_backend})")
    axes.set_ylabel("Score (0–1)")
    axes.legend()
    figure.savefig(path, dpi=150)


def write_review(records: list[dict], rows: dict, path: Path) -> None:
    if path.exists():
        return
    candidates = [record for record in records if record["version"] == "V3"]
    if len(candidates) < 10 or settings.llm_backend == "mock":
        return
    # Round-robin across question types for a reproducible, mixed sample.
    groups = {}
    for record in candidates:
        groups.setdefault(record["type"], []).append(record)
    sample = [group[i] for i in range(10) for group in groups.values() if i < len(group)][:10]
    fields = ["q_id", "type", "question", "reference_answer", "answer", "context",
              "correctness", "faithfulness", "human_correctness", "human_faithfulness", "notes"]
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows({**record, "reference_answer": rows[record["q_id"]]["reference_answer"]}
                         for record in sample)


def review_agreement(path: Path) -> None:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 10:
        raise ValueError("Expected ten reviewed answers.")
    for metric in ("correctness", "faithfulness"):
        scores = [(int(row[metric]), int(row[f"human_{metric}"])) for row in rows]
        if any(not (1 <= judge_score <= 5 and 1 <= human_score <= 5)
               for judge_score, human_score in scores):
            raise ValueError("All review scores must be between 1 and 5.")
        differences = [abs(judge_score - human_score) for judge_score, human_score in scores]
        print(f"{metric}: exact agreement {differences.count(0)}/10, "
              f"within one point {sum(diff <= 1 for diff in differences)}/10, "
              f"mean absolute difference {sum(differences) / 10:.2f}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--versions", nargs="+", choices=["V1", "V2", "V3"], default=["V1", "V2", "V3"])
    p.add_argument("--testset", default=str(ROOT / "data" / "testset" / "testset.csv"))
    p.add_argument("--limit", type=int)
    p.add_argument("--no-judge", action="store_true")
    p.add_argument("--refresh", action="store_true", help="Ignore cached answers for selected questions")
    p.add_argument("--review", type=Path, help="Summarize agreement on a completed human review CSV")
    a = p.parse_args()
    if a.review:
        try:
            review_agreement(a.review)
        except (OSError, KeyError, ValueError) as error:
            p.error(f"could not read completed review: {error}")
        return
    with Path(a.testset).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))[: a.limit]
    if not rows:
        p.error("the evaluation needs at least one question")
    by_id = {row["q_id"]: row for row in rows}
    if len(by_id) != len(rows):
        p.error("question IDs must be unique")
    results = RESULTS / f"{settings.llm_backend}-{settings.embed_backend}"
    results.mkdir(parents=True, exist_ok=True)
    summary = []
    review_records = []
    for version in a.versions:
        path = results / f"{version}.jsonl"
        cached = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        done = {record["q_id"]: record for record in cached}
        for row in rows:
            fingerprint = hashlib.sha256(json.dumps(
                [row, settings.llm_model, settings.llm_model_fast, settings.top_k, settings.max_retries],
                sort_keys=True,
            ).encode()).hexdigest()
            rec = done.get(row["q_id"], {})
            if a.refresh or rec.get("fingerprint") != fingerprint:
                rec = run_one(version, row)
                rec["fingerprint"] = fingerprint
                with path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(rec) + "\n")
            elif a.no_judge or (rec.get("judge_model"), rec.get("judge_profile")) == (settings.judge_model, JUDGE_PROFILE):
                continue
            if not a.no_judge:
                rec.update(judge(row["question"], row["reference_answer"], rec["answer"], rec["context"]))
                rec["judge_model"] = settings.judge_model
                rec["judge_profile"] = JUDGE_PROFILE
            done[row["q_id"]] = rec
            if not a.no_judge:
                with path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(rec) + "\n")
            print(f"{version} {row['q_id']}: {rec['answer'][:80]!r}")
        recs = [done[r["q_id"]] for r in rows if r["q_id"] in done]
        review_records.extend(recs)
        with_src = [r for r in recs if by_id[r["q_id"]]["type"] in ("docs", "both")
                    and by_id[r["q_id"]]["source_doc_ids"]]
        hits = [any(d in r["retrieved_doc_ids"] for d in by_id[r["q_id"]]["source_doc_ids"].split(";")) for r in with_src]
        tools = [tool_correct(r, by_id[r["q_id"]]["expected_tool_result"], by_id[r["q_id"]]["tool_name"])
                 for r in recs]
        tools = [t for t in tools if t is not None]
        unans = [r for r in recs if r["type"] == "unanswerable"]
        mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None  # noqa: E731
        summary.append({
            "version": version, "n": len(recs),
            "recall@k": mean(hits) if version != "V1" else None,
            "correctness": mean([r["correctness"] for r in recs]) if not a.no_judge else None,
            "faithfulness": mean([r["faithfulness"] for r in recs]) if not a.no_judge else None,
            "tool_accuracy": mean(tools),
            "refusal_accuracy": mean([r["answer"].strip().casefold() == NOT_COVERED.casefold() for r in unans]),
            "mean_retries": mean([r["retries"] for r in recs]),
            "mean_crag_requeries": mean([r["crag_requeries"] for r in recs]),
            "mean_seconds": mean([r["seconds"] for r in recs]),
        })
    with (results / "summary.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    write_chart(summary, results / "comparison.png")
    if not a.no_judge:
        write_review(review_records, by_id, results / "human_review.csv")
    for s in summary:
        print(s)


if __name__ == "__main__":
    main()
