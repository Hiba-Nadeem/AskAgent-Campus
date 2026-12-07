---
title: "AskAgent: An Agentic RAG Campus Assistant for FAST-NUCES"
subtitle: "AI4009 Generative AI, Fall 2026. Group project, Option 1, Track 1 (Campus Assistant)"
---

**Group members:** <!-- FILL: name and roll number of every member -->
[Name, roll number] · [Name, roll number] · [Name, roll number] · [Name, roll number]

**Code:** `askagent/` in the submitted zip (also https://github.com/Hiba-Nadeem/AskAgent-Campus). Setup and commands are in `README.md`.

## 1. Introduction

Students at FAST-NUCES ask the same questions every semester: *Can I still withdraw from this course? What CGPA do I need to get off academic warning? How many credit hours do I need for FYP-I?* The answers are spread over a 2026 rules handbook, a student handbook, a 2023 FYP handbook, fee and admission pages, twelve programme pages and three semester calendars, and many of them need a small calculation on top of a rule.

AskAgent answers these questions with citations. Four agents in LangGraph share the work: a **Router** decides what a question needs, a **Retrieval Agent** searches the documents, a **Tool Agent** runs a CGPA calculator and a deadline calculator, and an **Answer + Verifier Agent** writes a cited answer and sends it back for another search when the sources do not support it. As our paper extension we implemented **Corrective RAG** (Yan et al., 2024), which grades the retrieved chunks *before* an answer is written. We compare the LLM alone (V1), AskAgent (V2) and AskAgent with Corrective RAG (V3) on a 30-question test set.

## 2. Corpus (Part A)

**46 documents, about 37,000 words**, each with title, publisher, source URL, document date and retrieval date in `data/metadata.csv`.

| Source | Docs | Split | Date |
|---|---|---|---|
| Undergraduate Academic Rules and Regulations (nu.edu.pk PDF) | 10 | one per chapter | June 2026 |
| Student Handbook (nu.edu.pk PDF) | 10 | one per section | June 2026 |
| BS Final Year Project Handbook (nu.edu.pk PDF, mostly scanned) | 9 | one per section | Oct 2023 |
| Fee Structure 2026-27, Admission Schedule 2026 (nu.edu.pk) | 2 | whole page | 2026 |
| BS/BBA programme pages with study plans (nu.edu.pk) | 12 | one per programme | Dec 2026 |
| Fall 2026 and Summer 2026 Academic Plans, Spring 2026 Lahore exam schedule | 3 | whole calendar | 2025-26 |

The website documents were downloaded on 1 December 2026. The three calendars are not posted publicly; a group member provided the copies circulated to students.

**Cleaning.** Text PDFs were rebuilt line by line from word positions, so rule numbers stay attached to their text and table rows stay together; headers, footers and tables of contents were removed. The FYP handbook is scanned (pages 3 to 38), so it was OCR'd with Tesseract at 300 dpi and corrected. Tables that the PDF text layer scrambles (retake policy, library loans, FYP evaluation weights and milestones) and the two image calendars were transcribed by hand from the page images. Two Student Handbook sections that repeat Academic Rules chapters word for word were left out, because duplicates crowd retrieval.

**Verification.** A script (`corpus_build/scripts/verify_corpus.py`) compared 2,256 lines and table cells with the sources word for word; all match apart from the hand-transcribed tables, which were checked against the page images. Every calendar date printed with a weekday was checked against the real calendar.

**Inconsistencies in FAST's own documents** were kept as published, because a real assistant has to cope with them: the 2023 FYP handbook says 100 credit hours are needed for FYP-I while the 2026 programme pages say 103 (106 to 108 for engineering); the Cyber Security and Data Science pages say 137 credit hours to graduate but their own credit tables add up to 134.

**Chunking and embedding.** Documents are split into blocks (paragraphs, list items, table rows) that are packed into chunks of at most **150 words with a 25-word overlap**, never splitting a rule or a table row. We used 150 words instead of the brief's "about 300 tokens" because all-MiniLM-L6-v2 truncates its input at 256 word-pieces: a 300-token chunk would be cut off before it was embedded. Each chunk is embedded together with its document title and nearest heading, so an isolated rule such as "4.25 The deadline to withdraw ..." still carries "Chapter 4: Registration / Withdrawal from a Course". This gives **298 chunks**, embedded with **all-MiniLM-L6-v2** and stored in a persistent **Chroma** collection (cosine distance) with their title, source URL and date.

**Test set** (`data/testset/testset.csv`): **30 questions**, each with a reference answer and its source documents: 15 answerable from the documents alone, 11 that need a tool (5 tool-only, 6 that need a rule *and* a calculation), and 4 that the documents cannot answer (fees in 2028, the Spring 2027 start date, the campus director, the 2026 closing merit). We checked every reference answer against the source text, and a unit test checks that every expected tool result is what the tool actually returns.

## 3. Architecture (Part B)

![The AskAgent graph as drawn by LangGraph (V3, with the CRAG node; V2 has a direct retrieval-to-answer edge). The router-to-tools edge carries both the `tool` and the `both` routes; after the tools, `both` continues to retrieval.](graph.png){ width=55% }

| Agent | What it does | Model |
|---|---|---|
| **Router** | Labels the question `docs`, `tool`, `both` or `out_of_scope` (JSON output). Out-of-scope questions get a polite one-line decline. | gpt-oss-20b |
| **Retrieval** | Rewrites the question into the documents' vocabulary ("withdrawal from a course", "semester freeze"), then retrieves the top **k = 4** chunks. On a retry it adds the verifier's feedback to the rewrite and widens k by 2. | gpt-oss-20b |
| **Tool** | Extracts JSON arguments from the question and calls `cgpa` (SGPA, new CGPA with repeated courses replacing old grades per Rule 2.7, GPA needed for a target) and `academic_date` (add/drop, freeze and withdrawal deadlines from the 2026 calendars). Bad arguments become an error message instead of a crash. | gpt-oss-120b |
| **Answer** | Answers only from the numbered sources, citing chunks as [1], [2] and tool results as [T1]; replies "The documents do not cover this." when they do not. | gpt-oss-120b |
| **Verifier** | Checks every claim against the sources. If any claim is unsupported, the question goes back to Retrieval with feedback, **at most 2 retries**; after that the answer is returned with a note saying which part could not be verified. | gpt-oss-20b |

The tools read the same data as the corpus: grade points come from Rule 2.3 and deadlines from the three calendars. Two Spring 2026 deadlines are not printed in any calendar, so the tool derives them from a rule (add/drop at the end of week 2 by Rule 4.19, withdrawal on the last day of makeup week by Rule 4.25) and marks them as derived, and the Answer Agent is told to say so.

All LLMs are free Groq models (the Llama models we planned to use were retired on 16 August 2026). A rule-based mock LLM and a hashing embedder let the whole graph run offline; the 23 unit tests use them to check the chunking, the tools against the rules, every route end to end and every CRAG branch.

## 4. Paper extension: Corrective RAG (Part C)

**Idea.** Corrective RAG (Yan et al., 2024) adds a *retrieval evaluator* between retrieval and generation. It grades the retrieved documents and takes one of three actions: **Correct** (keep and refine the relevant knowledge), **Incorrect** (discard it and search again; the paper uses web search) or **Ambiguous** (combine both). We chose it because it complements our Verifier: the Verifier checks the *answer after* it is written, while CRAG checks the *evidence before*, so V2 against V3 isolates the effect of the pre-answer check.

**Our implementation** (`src/askagent/extensions/crag.py`, a new `crag` node between Retrieval and Answer):

1. One call to gpt-oss-20b grades every retrieved chunk `correct`, `ambiguous` or `incorrect`. A chunk about a different programme, semester or year is at most `ambiguous`.
2. **Correct** (at least one chunk is correct): only the correct chunks are passed on. This is our simplified *knowledge refinement*: off-topic chunks never reach the answer prompt.
3. **Incorrect** (all chunks incorrect): the chunks are dropped, the query is rewritten with feedback, and the corpus is searched again with k = 8.
4. **Ambiguous**: the ambiguous chunks are kept *and* one re-query (k = 8) adds new chunks.
5. Re-queried chunks are graded too and incorrect ones are dropped. If nothing useful is left, the Answer Agent receives no chunks and says the documents do not cover the question.

**Simplifications.** The paper trains a T5 evaluator and decomposes documents into sentence-level strips; we use an LLM grader prompt and chunk-level filtering. Instead of web search we re-query our own corpus, because AskAgent must cite FAST's documents rather than the open web.

## 5. Evaluation (Part D)

**Setup.** All three versions answer the same 30 questions. V1 is gpt-oss-120b with no documents and no tools, asked to say "The documents do not cover this." when it does not know. Answers are scored 1 to 5 for correctness (against the reference) and faithfulness (against the sources shown) by an LLM judge from a different model family, **Qwen3.8-27B**, so no model grades its own answers. Recall@4 counts whether a reference source document is among the first four chunks retrieved. It is measured on the 18 questions where retrieval ran and a source exists; tool-only routes skip retrieval by design. Context recall counts the same thing over the chunks finally given to the Answer Agent, after CRAG filtering. Tool accuracy checks the tool's main output (the required GPA, the CGPA or SGPA, or whether the deadline allows the action) against the expected value.

**Table 1. Results on the 30-question test set** (`eval/results/summary.csv`; every answer, trace and judge reason is in `eval/results/V*.jsonl`).

| Metric | V1 LLM alone | V2 AskAgent | V3 AskAgent + CRAG |
|---|---|---|---|
| Recall@4, first search (18 questions) | n/a | 100% | 100% |
| Context recall, after CRAG (18 questions) | n/a | 100% | 94% |
| Correctness, judge (1-5) | 2.73 | **4.53** | 4.43 |
| Faithfulness, judge (1-5) | n/a | **5.00** | 4.87 |
| Tool accuracy (11 questions) | n/a (no tools) | **100%** | 82% |
| Correct refusals (4 unanswerable) | 75% | **100%** | **100%** |
| False refusals (26 answerable) | 8 | **0** | **0** |
| Verifier retries per question | n/a | 0.10 | 0.03 |
| CRAG re-queries (total) | n/a | n/a | 6 |
| Seconds per question | 0.6 | 8.4 | 18.1 |

![Results on the 30 questions. Left: LLM-judge scores. Right: rates. n/a: the measure does not apply to V1, which has no retrieval, sources or tools.](results_bar.png){ width=100% }

**Checking the judge.** We reviewed a fixed, seeded sample of 10 answers in `eval/results/human_check.csv`, covering every question type, and compared human ratings with the judge. Human and judge correctness ratings agreed exactly on 10/10 answers (mean absolute difference 0.00). Faithfulness ratings agreed exactly on 8/10 answers and within one point on 8/10 (mean absolute difference 0.50). The two faithfulness disagreements were Q22: human ratings were lower because the answer used evidence from the wrong semester and confused dropping with withdrawal, while the judge treated claims supported by the shown passages as faithful. The human ratings were recorded after the judge columns were present, so this is a review rather than a blind assessment. Outside the sample, we found one clear judge error: V1's refusal on Q07 (the 2026-27 fee) scored 5 for correctness, although the rubric gives a refusal 1 when the reference has an answer.

**Discussion.** *Retrieval and tools are what make the assistant reliable (V1 against V2).* Without documents, the model refused 8 answerable questions and invented specific numbers on many others: a 75% attendance rule (the real rule is 100%, with up to 20% condonable), 120 credit hours for FYP-I (the real figure is 103), library limits of 5 books for 30 days (really 4 books for two weeks), and a named campus director. V2 raised correctness from 2.73 to 4.53, produced no false refusals, refused all four unanswerable questions, and every tool result was correct. *Corrective RAG did not help overall on this test set (V2 against V3).* On 25 of the 30 questions V2 and V3 scored the same. V3 was better on 2 (Q14, Q12) and worse on 3 (Q13, Q22, Q02). It also doubled the time per question. The main reason is that our retrieval was already good: the right document was in the top 4 for every question that retrieved, so there was little for a pre-answer filter to correct. Meanwhile, chunk-level filtering sometimes removed evidence the answer needed (failure cases 1 and 3). CRAG did what it promised on Q14. It removed the outdated 2023 FYP handbook chunk, so the answer gave the current 103 credit hours instead of 100, and on unanswerable questions it re-queried before refusing. The difference in tool accuracy is not caused by CRAG. The router sent Q22 and Q23 to `docs` in the V3 run and to `both` in the V2 run, even at temperature 0, so some of the V2/V3 difference is run-to-run noise in the LLM calls. With 30 questions, a difference of one or two questions is within that noise.

## 6. Failure cases

1. **Q13, V3: CRAG's filtering reversed a rule.** *"Can I get a retake exam if I miss my final because I am going for Umrah?"* V2 answered correctly (no). In V3, the first answer said the documents do not cover it and the verifier rejected it; on the retry, CRAG graded as `correct` only the chunk listing "Religious events with flexible dates (such as Umrah, Aitekaf leave)". It dropped the chunk containing that list's heading, *"Retake examination applications will **not** be considered in the following cases"*. Without the heading, the Answer Agent read the list as allowed reasons and answered "Yes". The Verifier passed it because nothing in the remaining chunk contradicted it. **Cause:** chunk-level knowledge refinement separates a list from the sentence that gives it meaning. **Fix:** keep a chunk's neighbours, or its section heading, with any chunk graded correct, or grade sentence-level strips as the paper does.

2. **Q22, V2 and V3: "drop" became "withdraw".** *"Can I drop a course on 25 August 2026?"* The Retrieval Agent rewrote the query as "withdrawal from a course 25 August 2026". In V2 the Tool Agent returned the correct add/drop deadline (28 Aug), but the Answer Agent used the retrieved withdrawal rule instead and answered with the 11 December withdrawal deadline (correctness 2). In V3 the router chose `docs`, so no tool ran, and CRAG kept only a chunk from the *Summer* 2026 calendar (withdrawal deadline 7 Aug). The answer said "No", for the wrong semester (correctness 1). **Cause:** query rewriting merged two different FAST rules (add/drop within the first two weeks, Rule 4.19; withdrawal until makeup week, Rule 4.25), and the CRAG grader did not apply its own rule that a chunk about another semester is at most "ambiguous". **Fix:** tell the rewriter to keep add/drop, withdraw and freeze as separate terms, and pass the tool's semester to the grader.

3. **Q12, V2 and V3: a two-part question lost one part.** *"How long do I have to apply for rechecking of a final exam, and what does it cost?"* The answer needs two documents: Rule 5.21 (seven days) and the fee page (Rs. 500). In V2 the first answer was correct, but the Verifier wrongly rejected it. The retry search replaced the chunks instead of adding to them: the new chunks had the fee but not Rule 5.21, so the final answer said the deadline was not specified (correctness 2). In V3, CRAG graded the fee-page chunk `incorrect` and dropped it, so that answer had the deadline but no fee (correctness 3). **Cause:** both the retry and CRAG treat a question as having one information need. **Fix:** on a retry, merge new chunks with the old ones instead of replacing them, and split multi-part questions into sub-queries before grading.

## 7. Limitations

The corpus is a dated snapshot: rules are as of June 2026, the FYP handbook is from 2023, and only the 2026 semesters have calendars, so the date tool cannot answer for 2027. The Spring 2026 calendar is Lahore's. Thirty questions is a small test set, and LLM calls vary between runs even at temperature 0 (the router chose differently for 3 questions between the V2 and V3 runs). The judge is an LLM, checked by hand on only 10 answers. We fixed two engineering problems found during the run (gpt-oss occasionally attempting a native tool call, and its unusual citation characters) before finishing it, but did not tune any prompt on the test questions.

## 8. Contribution statements

<!-- FILL: each member writes their own statement, in their own words. -->

- **[Name]:**
- **[Name]:**
- **[Name]:**
- **[Name]:**

## References

- S.-Q. Yan, J.-C. Gu, Y. Zhu, Z.-H. Ling. *Corrective Retrieval Augmented Generation.* arXiv:2401.15884, 2024.
- N. Reimers, I. Gurevych. *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks.* EMNLP 2019 (all-MiniLM-L6-v2).
- LangGraph, https://langchain-ai.github.io/langgraph/ · Chroma, https://www.trychroma.com/ · Groq, https://console.groq.com/
- FAST-NUCES. Undergraduate Academic Rules and Regulations 2026; Student Handbook 2026; BS Final Year Project Handbook 2023; Fee Structure 2026-27; Admission Schedule 2026; programme pages. https://nu.edu.pk
