"""LLM-as-judge for Part D: correctness and faithfulness, each 1 to 5.

The judge is a different model family from the answering model (JUDGE_MODEL in .env), so a
model never grades its own answers. The brief asks us to check the judge ourselves on 10
questions: eval/human_check.py samples them and reports the agreement.
"""
from askagent.llm import get_judge_llm

JUDGE = """You grade an assistant's answer to a student's question about FAST-NUCES rules.
Correctness (1-5): how well the answer matches the reference answer.
  5 = same key facts and conclusion; 4 = right conclusion, a minor detail missing or extra;
  3 = partly right; 2 = mostly wrong or missing the key fact; 1 = wrong, or a refusal when the reference has an answer.
  If the reference is "The documents do not cover this.", an answer that says it does not know or that the
  documents do not cover it scores 5, and an answer that invents specific facts scores 1.
Faithfulness (1-5): how well every claim in the answer is supported by the sources shown (5 = all supported,
1 = mostly unsupported). An honest "The documents do not cover this." is faithful (5).
Return JSON: {"correctness": <1-5>, "faithfulness": <1-5>, "reason": "<one sentence>"}"""


def _score(x) -> int | None:
    try:
        return min(5, max(1, int(round(float(x)))))
    except (TypeError, ValueError):
        return None


def judge(question: str, reference: str, answer: str, sources: str, has_sources: bool = True) -> dict:
    user = (f"Question: {question}\n\nReference answer: {reference}\n\nSources shown to the assistant:\n"
            f"{sources or '(none)'}\n\nAssistant answer: {answer}")
    out = get_judge_llm().json("judge", JUDGE, user)
    return {"correctness": _score(out.get("correctness")),
            # V1 (the LLM alone) is shown no sources, so faithfulness to sources does not apply to it
            "faithfulness": _score(out.get("faithfulness")) if has_sources else None,
            "judge_reason": out.get("reason", "")}
