"""LLM access. Every agent calls `get_llm()` and uses two methods:

    llm.text(task, system, user)  -> str
    llm.json(task, system, user)  -> dict   (the model is asked for JSON only)

`task` names the calling agent ("router", "rewrite", "tool_args", "answer", "verify",
"crag_grade", "judge"). The real model ignores it; MockLLM uses it to fake a sensible
reply so the whole graph can run offline (LLM_BACKEND=mock).
"""
import json
import re
from functools import lru_cache

from .config import settings


def _extract_json(raw: str) -> dict:
    """Pull the first {...} object out of a model reply (models sometimes add text around it)."""
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S)  # reasoning models
    start = raw.find("{")
    if start == -1:
        raise ValueError(f"no JSON object in reply: {raw[:200]!r}")
    depth = 0
    for i, ch in enumerate(raw[start:], start):
        depth += ch == "{"
        depth -= ch == "}"
        if depth == 0:
            return json.loads(raw[start:i + 1])
    raise ValueError(f"unbalanced JSON in reply: {raw[:200]!r}")


class GroqLLM:
    def __init__(self, model: str, fast_model: str):
        if not settings.groq_api_key or settings.groq_api_key.startswith("your_"):
            raise RuntimeError("GROQ_API_KEY is not set. Copy .env.example to .env and add your key, "
                               "or set LLM_BACKEND=mock to run offline.")
        self.main = self._chat(model)
        self.fast = self._chat(fast_model)

    @staticmethod
    def _chat(model: str):
        from langchain_groq import ChatGroq

        # gpt-oss models reason before answering; "low" keeps that short, which keeps us inside the
        # free tier's 8,000 tokens per minute. max_retries waits out 429 rate-limit replies.
        extra = {"reasoning_effort": settings.reasoning_effort} if "gpt-oss" in model else {}
        return ChatGroq(model=model, temperature=0, api_key=settings.groq_api_key, max_retries=8, **extra)

    NO_TOOLS = "\n\nDo not call any function or tool. Write your whole reply as plain text."

    def text(self, task: str, system: str, user: str, fast: bool = False) -> str:
        from groq import BadRequestError

        first, other = (self.fast, self.main) if fast else (self.main, self.fast)
        # gpt-oss sometimes answers a prompt that talks about "tools" with a native function call, which
        # Groq rejects (400 tool_use_failed). At temperature 0 the same prompt fails the same way, so
        # retry with an explicit instruction, then with the other model.
        attempts = [(first, system), (first, system + self.NO_TOOLS), (other, system + self.NO_TOOLS)]
        for i, (model, sys_prompt) in enumerate(attempts):
            try:
                reply = model.invoke([("system", sys_prompt), ("human", user)])
                return re.sub(r"<think>.*?</think>", "", reply.content, flags=re.S).strip()
            except BadRequestError as e:
                if "tool_use_failed" not in str(e) or i == len(attempts) - 1:
                    raise

    def json(self, task: str, system: str, user: str, fast: bool = False) -> dict:
        system = system + "\n\nReply with one JSON object only. No text before or after it."
        raw = self.text(task, system, user, fast)
        try:
            return _extract_json(raw)
        except (ValueError, json.JSONDecodeError):
            raw = self.text(task, system, user + "\n\nYour last reply was not valid JSON. Reply with JSON only.", fast)
            return _extract_json(raw)


class MockLLM:
    """Rule-based stand-in for offline runs and tests. Not used for real results."""

    OUT_OF_SCOPE = ("weather", "capital of", "recipe", "cricket", "movie", "bitcoin", "stock price")
    TOOL_PATTERN = r"\b[abcdf][+-]? in an? \d|credit course|what is my (s|c)?gpa|gpa do i need"

    def text(self, task: str, system: str, user: str, fast: bool = False) -> str:
        if task == "answer":
            m = re.search(r"\[1\][^\n]*\n(.+?)(?:\n\[\d+\]|\Z)", user, flags=re.S)
            tool = re.search(r"\[T1\] (.+)", user)
            if tool and not m:
                return f"{tool.group(1).strip()} [T1]"
            if m:
                first = re.split(r"(?<=[.!?])\s", m.group(1).strip())[0]
                return f"{first} [1]" + (f" Tool result: {tool.group(1).strip()} [T1]" if tool else "")
            return "The documents do not cover this."
        if task == "decline":
            return "Sorry, I can only answer questions about FAST-NUCES rules, fees, courses and the academic calendar."
        return user.split("Question:", 1)[-1].strip().splitlines()[0]

    def json(self, task: str, system: str, user: str, fast: bool = False) -> dict:
        q = user.split("Question:", 1)[-1].lower()
        if task == "router":
            if any(w in q for w in self.OUT_OF_SCOPE):
                return {"route": "out_of_scope", "reason": "mock: off-topic keyword"}
            needs_tool = bool(re.search(self.TOOL_PATTERN, q) or re.search(r"\d{1,2} \w+ 20\d\d|\d{4}-\d\d-\d\d", q))
            if needs_tool and any(w in q for w in ("withdraw", "drop", "freeze", "deadline")):
                return {"route": "both", "reason": "mock: date question about a rule"}
            return {"route": "tool" if needs_tool else "docs", "reason": "mock"}
        if task == "rewrite":
            return {"query": q.strip().split("\n")[0]}
        if task == "tool_args":
            return _mock_tool_args(q)
        if task in ("verify",):
            return {"supported": True, "unsupported_claims": [], "feedback": ""}
        if task == "crag_grade":
            return {"grades": ["correct"] * user.count("Passage [")}
        if task == "judge":
            return {"correctness": 3, "faithfulness": 3, "reason": "mock judge"}
        return {}


def _mock_tool_args(q: str) -> dict:
    date = re.search(r"(\d{4}-\d\d-\d\d)", q)
    if date or "withdraw" in q or "drop" in q or "freeze" in q:
        action = "withdraw" if "withdraw" in q else "add_drop" if "drop" in q else "freeze"
        return {"calls": [{"tool": "academic_date", "args": {"action": action, "on_date": date.group(1) if date else None}}]}
    grades = re.findall(r"\b([abcdf][+-]?)\b in a (\d)", q)
    return {"calls": [{"tool": "cgpa", "args": {"courses": [{"credit_hours": int(c), "grade": g.upper()} for g, c in grades]}}]}


@lru_cache(maxsize=1)
def get_llm():
    if settings.llm_backend == "mock":
        return MockLLM()
    return GroqLLM(settings.llm_model, settings.llm_model_fast)


@lru_cache(maxsize=1)
def get_judge_llm():
    if settings.llm_backend == "mock":
        return MockLLM()
    return GroqLLM(settings.judge_model, settings.judge_model)
