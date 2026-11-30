"""LLM-as-judge for Part D: correctness and faithfulness, each 1 to 5.

Use a different model family from the answering model (JUDGE_MODEL in .env).
The brief requires you to score 10 answers yourselves and report agreement with the judge:
fill the `human_correctness` / `human_faithfulness` columns in the results CSV for 10 rows.
"""
from askagent.llm import get_judge_llm

JUDGE = """You grade an assistant's answer to a student's question about FAST-NUCES rules.
Correctness (1-5): how well the answer matches the reference answer (5 = same facts, 1 = wrong or missing).
Faithfulness (1-5): how well every claim in the answer is supported by the sources shown (5 = all supported,
1 = mostly unsupported). An honest "The documents do not cover this." is faithful.
Return JSON: {"correctness": <1-5>, "faithfulness": <1-5>, "reason": "<one sentence>"}"""


def judge(question: str, reference: str, answer: str, sources: str) -> dict:
    user = (f"Question: {question}\n\nReference answer: {reference}\n\nSources shown to the assistant:\n"
            f"{sources or '(none)'}\n\nAssistant answer: {answer}")
    out = get_judge_llm().json("judge", JUDGE, user)
    return {"correctness": int(out.get("correctness", 0)), "faithfulness": int(out.get("faithfulness", 0)),
            "judge_reason": out.get("reason", "")}
