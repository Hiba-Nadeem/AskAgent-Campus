# AskAgent Campus Assistant — Project Report

AI4009 Generative AI, Fall 2026 · Option 1, Track 1

## Problem and scope

AskAgent answers questions about FAST-NUCES academic policy, programmes, fees, admissions, FYP and the 2026 calendars. It returns citations so students can inspect the supporting passage. Two deterministic tools calculate GPA and compare dates against recorded calendar deadlines.

## Corpus and retrieval

The corpus contains 46 documents drawn from undergraduate academic regulations, the student and FYP handbooks, programme and admissions pages, and three academic calendars supplied by a group member. Extraction used position-aware PDF parsing, OCR for the scanned FYP handbook, and manual transcription for selected tables and calendars. The Spring 2026 schedule is explicitly Lahore-specific. Source locations and dates are recorded in `data/metadata.csv`. The original source bundle is required to reproduce the corpus build and independently check the transcriptions.

The index packs paragraphs, list items and table rows under their headings, targeting 150 words with 25 words of overlap. Document titles and headings provide context for short rules and table rows. MiniLM encodes the chunks for cosine search in Chroma. The hash embedder supports offline tests.

## Agent workflow and extension

The LangGraph Router sends a question to document retrieval, a tool, both, or a decline. Retrieval rewrites the question and returns four chunks by default. The Answer agent cites numbered passages and tool results. The Verifier checks support and can send document questions through two more retrieval attempts with feedback and larger candidate sets.

V3 adapts the retrieval-evaluation step from Yan et al. A chunk grader uses the question and source metadata to decide whether evidence directly answers the question, offers partial support, or is irrelevant. Directly relevant chunks are retained. With partial or irrelevant evidence only, one rewritten search over the local corpus expands the candidate set, grades new chunks, and merges useful results by chunk ID. This adaptation uses whole chunks and a closed campus corpus. [Corrective Retrieval Augmented Generation](https://arxiv.org/abs/2401.15884).

## Evaluation design

The 30 questions include 16 document questions, ten tool-assisted questions and four unanswerable questions. Comparison runs use V1 (standalone LLM), V2 (agent graph) and V3 (agent graph with Corrective RAG). Retrieval hit rate measures whether at least one reference document appears in the final context for a document or combined question. This metric gives partial credit on questions that require multiple sources. The independent judge scores answer correctness and evidence faithfulness on a 1–5 scale. V1 has no supplied evidence, which limits how its faithfulness score can be interpreted. Tool accuracy uses the named tool and expected output field. The runner also reports refusal accuracy, retries, corrective searches and latency.

All 90 live answers were generated with Groq. V2 and V3 used MiniLM embeddings and Chroma to retrieve passages. A separate Qwen 3.8 27B judge scored the responses. The ten-answer human review worksheet is ready for independent scoring.

| Metric | V1 | V2 | V3 |
| --- | --- | --- | --- |
| Source hit rate | — | 0.905 | 0.905 |
| Correctness / 5 | 2.4 | 4.633 | 4.433 |
| Faithfulness / 5 | 3.133 | 4.967 | 4.967 |
| Tool accuracy | 0.0 | 1.0 | 1.0 |
| Exact refusal | 1.0 | 0.75 | 0.25 |
| Mean seconds | 1.634 | 12.605 | 28.492 |

V2 and V3 both matched all ten tool expectations and tied on reference-document hits. V3 took 2.26 times as long on average and scored lower on correctness. Exact refusal is based on four questions and requires the prescribed sentence. A differently worded decline receives no credit under that metric.

## Qualitative review

The offline smoke run completed all 90 version-question combinations. The date-tool rubric checks the requested date, semester, action, deadline and eligibility by timing. The mock grader labels every passage as correct and the mock answer takes the first passage, so these traces show what the pipeline passes between stages. The following observations are from the separate offline smoke run.

| Question | Offline V3 observation and what to check live |
| --- | --- |
| EX17, FYP-I credits | The FYP handbook reached the final context, while the BS CS page was missing. The mock answered with an unrelated FYP registration detail. Check for both the 100-credit and 103-credit statements in the live context. |
| EX18, BS Cyber Security graduation | The programme page ranked fourth and the mock quoted report formatting from the first passage. Check whether live grading keeps the relevant programme evidence and the answer cites the conflicting 137 and 134 credit figures. |
| EX28, Spring 2027 makeup week | The mock quoted an unrelated AI policy when no relevant calendar was retrieved. Check whether the live system gives the prescribed refusal. |

In the live runs, V2 answered EX13 with a refusal even though retrieval found the fee document. The relevant deposit amount was absent from the selected passages. On EX17, V2 omitted both requested FYP figures yet received full correctness credit from the judge. On EX18, V2 gave the 137-credit requirement and missed the conflicting 134-credit breakdown. These cases show why a document hit alone is insufficient and why judge scores need independent review.

## Limitations

Calendar coverage comes from the attached snapshot and varies by semester. A deadline result describes timing and still needs the applicable eligibility and approval rules. The GPA calculator handles weighted averages, target GPA and repeat-course replacement when the previous grade and unchanged credit weight are supplied. Source conflicts and coverage gaps affect both the generated answers and how benchmark results should be interpreted.
