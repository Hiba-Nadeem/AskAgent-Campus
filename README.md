# AskAgent: Agentic RAG Campus Assistant for FAST-NUCES

AI4009 Generative AI, Fall 2026, group project. Option 1, Track 1 (Campus Assistant).
AskAgent answers student questions about FAST-NUCES rules, fees, programmes, the FYP process and the
2026 academic calendars. It cites its sources and uses a CGPA calculator and a deadline calculator.
Four LangGraph agents run it: Router, Retrieval, Tool, and Answer + Verifier.

## Status

| Part | Weight | State |
| --- | --- | --- |
| A. RAG pipeline | 15% | Corpus done (46 documents). Chunking, MiniLM embeddings, Chroma and cited answers are working. **Test set: 4 examples, 26 to write.** |
| B. Agents in LangGraph | 20% | All four agents and the retry loop are working. Prompts need tuning on real questions. |
| C. Paper extension (Corrective RAG) | 15% | Node is wired in and grades chunks. **The correction logic is a TODO** in `src/askagent/extensions/crag.py`. |
| D. Evaluation | 14% | Runner for V1/V2/V3 with recall@k, judge, tool and refusal accuracy. **Bar chart, human judge check and failure cases: TODO.** |
| E. Report | 10% | Not started. `docs/PROJECT_NOTES.md` has the corpus and design decisions to draw from. |

## Setup (Windows, VS Code)

```powershell
git clone https://github.com/Hiba-Nadeem/askagent.git
cd askagent
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
copy .env.example .env        # then put your Groq key in .env
python -m askagent.ingest     # builds the vector index (first run downloads MiniLM, about 90 MB)
python -m askagent.cli --trace "Can I still withdraw from a course on 9 December 2026?"
```

Get a free Groq key at https://console.groq.com/keys. To try everything without a key, set `LLM_BACKEND=mock` in `.env`. The mock LLM only checks that the wiring works; its answers are not meaningful.

In VS Code, open the folder, pick the `.venv` interpreter, and use the **Run and Debug** panel. It has ready configurations: build index, ask (real or mock), Streamlit demo, draw graph, and evaluation.

## Commands

| What | Command |
| --- | --- |
| Build or rebuild the index | `python -m askagent.ingest` |
| Ask from the terminal | `python -m askagent.cli --trace "question"` (add `--crag` for V3) |
| Demo app | `streamlit run app.py` |
| Graph picture for the report | `python -m askagent.graph --draw docs/graph.png` |
| Evaluation | `python eval/run_eval.py` (or `--versions V2 --limit 5` while testing) |
| Tests (offline, no key) | `pytest` |
| Rebuild the corpus from source files | see `corpus_build/CORPUS_README.md` |

## How it works

```
question -> Router --docs----------------------> Retrieval -> [CRAG] -> Answer -> Verifier --ok--> answer
                   --tool---------> Tools ---------------------------> Answer
                   --both---------> Tools -> Retrieval
                   --out_of_scope-> polite decline
            Verifier --not supported--> back to Retrieval with feedback and larger k (at most 2 retries)
```

| File | Role |
| --- | --- |
| `src/askagent/ingest.py` | Heading-aware chunking (150 words, 25 overlap), MiniLM embeddings, Chroma |
| `src/askagent/retriever.py` | Top-k search |
| `src/askagent/agents/router.py` | Router Agent and the out-of-scope reply |
| `src/askagent/agents/retrieval_agent.py` | Query rewriting and retrieval, using verifier feedback on retries |
| `src/askagent/agents/tool_agent.py` | Extracts tool arguments and runs the tools |
| `src/askagent/agents/answer_agent.py` | Cited answer, verifier, retry decision |
| `src/askagent/agents/prompts.py` | Every prompt, in one place |
| `src/askagent/tools/cgpa.py` | SGPA, updated CGPA, GPA needed for a target (Rule 2.3 grade points) |
| `src/askagent/tools/dates.py` | Add/drop, freeze and withdrawal deadlines from the 2026 calendars |
| `src/askagent/extensions/crag.py` | Part C: Corrective RAG (TODO) |
| `src/askagent/graph.py` | The LangGraph graph |
| `eval/run_eval.py`, `eval/judge.py` | Part D |
| `data/corpus/`, `data/metadata.csv` | The 46-document corpus |
| `data/tools/` | Grade points and calendar deadlines used by the tools |
| `data/testset/testset.csv` | Test set: 4 example rows. Add the other 26 with the same columns. |

## Rules from the brief to keep in mind

- Never commit `.env` or any API key (`.gitignore` already excludes it).
- Every member must be able to explain any part of this code in the viva.
- Free resources only: Groq free tier, MiniLM, local Chroma.
