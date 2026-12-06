"""Part D: check the LLM judge by hand on 10 answers.

Step 1  python eval/human_check.py --sample
        Writes eval/results/human_check.csv with 10 V2/V3 answers (a fixed, seeded mix of
        question types). Each group member reads the question, reference, sources and answer,
        and fills human_correctness and human_faithfulness (1-5) using the rubric in eval/judge.py.
        Do NOT look at the judge columns while scoring.
Step 2  python eval/human_check.py
        Prints how often the judge agrees with you: exact agreement, agreement within 1 point,
        and the mean absolute difference.
"""
import argparse
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"
OUT = RESULTS / "human_check.csv"
FIELDS = ["version", "q_id", "type", "question", "reference_answer", "answer", "context",
          "human_correctness", "human_faithfulness", "judge_correctness", "judge_faithfulness", "judge_reason"]


def sample(n: int = 10, seed: int = 4009):
    refs = {r["q_id"]: r for r in csv.DictReader(open(ROOT / "data" / "testset" / "testset.csv", encoding="utf-8"))}
    recs = []
    for v in ("V2", "V3"):
        path = RESULTS / f"{v}.jsonl"
        if path.exists():
            recs += [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]
    if not recs:
        raise SystemExit("Run eval/run_eval.py first.")
    rng = random.Random(seed)
    by_type = {}
    for r in recs:
        by_type.setdefault(r["type"], []).append(r)
    picked = []
    while len(picked) < n and any(by_type.values()):  # round-robin over question types
        for t in sorted(by_type):
            if by_type[t] and len(picked) < n:
                picked.append(by_type[t].pop(rng.randrange(len(by_type[t]))))
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in picked:
            w.writerow({"version": r["version"], "q_id": r["q_id"], "type": r["type"], "question": r["question"],
                        "reference_answer": refs[r["q_id"]]["reference_answer"], "answer": r["answer"],
                        "context": r["context"], "human_correctness": "", "human_faithfulness": "",
                        "judge_correctness": r.get("correctness"), "judge_faithfulness": r.get("faithfulness"),
                        "judge_reason": r.get("judge_reason", "")})
    print(f"Wrote {len(picked)} rows to {OUT}. Fill human_correctness and human_faithfulness.")


def agreement():
    rows = [r for r in csv.DictReader(OUT.open(encoding="utf-8")) if r["human_correctness"]]
    if not rows:
        raise SystemExit(f"Fill the human_* columns in {OUT} first.")
    for metric in ("correctness", "faithfulness"):
        pairs = [(int(r[f"human_{metric}"]), int(r[f"judge_{metric}"])) for r in rows
                 if r[f"human_{metric}"] and r[f"judge_{metric}"] not in ("", "None")]
        if not pairs:
            continue
        exact = sum(h == j for h, j in pairs) / len(pairs)
        within1 = sum(abs(h - j) <= 1 for h, j in pairs) / len(pairs)
        mad = sum(abs(h - j) for h, j in pairs) / len(pairs)
        print(f"{metric:12s} n={len(pairs)}  exact={exact:.0%}  within 1={within1:.0%}  mean |human-judge|={mad:.2f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--sample", action="store_true")
    a = p.parse_args()
    sample() if a.sample else agreement()
