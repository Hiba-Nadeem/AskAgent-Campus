# AskAgent project notes

A running record of what was decided, what was done and how, for the report, the presentation and the viva. Newest work is at the bottom.

## 1. Decisions

| Decision | Choice | Why |
| --- | --- | --- |
| Option | Option 1 (AskAgent), not Option 2 | Same marks (74). Clear steps, no proposal approval needed, still has a research part (Part C). |
| Track | Track 1, Campus Assistant | Official, current and detailed documents. Reference answers can be checked against FAST's own rules. The tools' inputs (grade points, deadlines) come straight from the corpus. Track 2 (Travel) had thin Wikivoyage articles and no real price data. |
| Paper (Part C) | Corrective RAG (Yan et al., 2024) | Grades chunks *before* answering, while our Verifier checks *after*, so V2 vs V3 is a clean comparison. Self-RAG and Adaptive-RAG overlap with the Router/Verifier. Lost in the Middle shows little with only 4 chunks. |
| LLM | Groq `openai/gpt-oss-120b` (agents), `openai/gpt-oss-20b` (fast steps) | Groq shut down `llama-3.3-70b-versatile` and `llama-3.1-8b-instant` on 2026-08-16 and recommends these as replacements. |
| Judge | A different model family (`JUDGE_MODEL`, default `qwen/qwen3.8-27b`) | A model should not grade its own answers. |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` | Named in the brief; free; runs on a laptop. |
| Vector store | Chroma (persistent, cosine) | Keeps title, source and date metadata with every chunk. |
| Chunk size | 150 words, 25-word overlap, never splitting a rule or table row | MiniLM truncates input at 256 word-pieces, so the brief's "about 300 tokens" would be cut off. 150 words is about 200 word-pieces, which leaves room for the title and heading that are embedded with each chunk. |

## 2. The corpus (Part A): what we did and how

**Result.** 46 documents, about 36,000 words, in `data/corpus/`. Each has title, source, URL and date in `data/metadata.csv`.

| Source | Docs | How it was split |
| --- | --- | --- |
| Undergraduate Academic Rules and Regulations 2026 (nu.edu.pk PDF) | 10 | One per chapter |
| Student Handbook 2026 (nu.edu.pk PDF) | 10 | One per section |
| BS Final Year Project Handbook 2023 (nu.edu.pk PDF, mostly scanned) | 9 | One per section |
| Fee Structure 2026-27, Admission Schedule 2026 (nu.edu.pk pages) | 2 | Whole page |
| 12 BS/BBA programme pages (nu.edu.pk) | 12 | One per programme |
| Fall 2026 Academic Plan, Spring 2026 Lahore quiz/exam schedule, Summer 2026 Academic Plan | 3 | Whole calendar |

**How the files were collected.** The coding workspace could not reach nu.edu.pk, so the files were downloaded through the Chrome browser on 2026-12-01 and uploaded. The three calendars are not posted publicly. A group member provided them, and the report should say so.

**How they were cleaned** (`corpus_build/scripts/`):

1. **Text PDFs.** Lines were rebuilt from word positions, so rule numbers stay attached to their text and table rows stay together. Page headers, footers, page numbers and tables of contents were removed. Paragraphs were rejoined, superscript ordinals fixed ("3 rd" became "3rd"), and Word "Error! Bookmark not defined." text removed. Chapters were detected by font size.
2. **The FYP handbook** is scanned (pages 3 to 38 are images). These pages were OCR'd with Tesseract at 300 dpi, common OCR slips corrected, and roman-numeral lists renumbered. The result was spell-checked: no OCR misspellings remain.
3. **Tables the PDF text layer scrambles** were transcribed by hand from page images:
   - the retake-exam policy table
   - the library loan table
   - the library information-literacy list
   - the FYP-1 milestones, FYP-2 schedule and FYP evaluation weights
4. **Web pages.** Only the main content block was kept. A commented-out old schedule table inside the admission page's HTML was removed. Study plans became one "Semester N" list each.
5. **Calendars.** The Fall plan (image) and Summer plan (scan) were transcribed by hand. The Spring file was parsed from Excel. Every date printed with a weekday was checked against the real calendar.

**What was left out, and why.**
- Student Handbook sections XI and XII are word-for-word repeats of Academic Rules chapters 9 and 10 (82% and 99.9% overlap). Duplicates crowd retrieval.
- Student Handbook section I is a one-paragraph pointer.
- From the FYP handbook: preface, acknowledgements, templates and forms, and the multi-page sample week-by-week tables (Tables 1a and 1b), which OCR could not read reliably.
- Older versions (2024 prospectus, 2025 handbooks), to avoid citing outdated figures.

**How it was verified** (`corpus_build/scripts/verify_corpus.py`).
- 2,256 lines and table cells from the text PDFs and web pages were compared word for word with the source. All match except:
  - the hand-transcribed tables, which were checked against the page images instead
  - one deliberate cleanup (the Word error text)
- No leftover headers, footers or broken characters.
- 17 key facts are present exactly.
- Rebuilding from the source files gives identical output.

**Inconsistencies in FAST's own documents.** These were kept as published, and they make good Part D failure cases:
- **FYP eligibility:** the FYP handbook (2023) says 100 credit hours. The 2026 programme pages say 103, or 106 to 108 for engineering.
- **Cyber Security page:** says 137 credit hours to graduate, but its credit breakdown table totals 134.
- **Data Science page:** its "Note 1" says 137 credit hours, but its credit breakdown table totals 134.
- **Fall 2026 plan:** "01 Dec 2026 (Mon)". 1 Dec 2026 is a Tuesday.
- **Spring 2026 schedule:** Eid ul Azha is listed as "Saturday - Sunday, 27-28 May" (actually Wednesday and Thursday). Eid ul-Fitr is listed as "Saturday - Sunday, 21-25 March" (a five-day range).

## 3. The code (Parts B to D): what is built

**Pipeline.**
- `ingest.py` splits each document into blocks (paragraphs, list items, table rows) and packs them into chunks under their nearest heading.
- Each chunk is embedded together with its document title and heading, so an isolated rule such as "4.25 The deadline to withdraw ..." still carries "Chapter 4: Registration / Withdrawal from a Course".
- Result: 298 chunks.

**Agents** (`src/askagent/agents/`):
- **Router:** labels each question docs, tool, both or out_of_scope, and returns JSON.
- **Retrieval:** an LLM rewrites the question into document vocabulary, then retrieves the top 4 chunks. On a retry, it adds the verifier's feedback and widens k by 2.
- **Tool:** the LLM extracts the arguments, then the tool runs. Bad arguments are reported rather than crashing the run.
- **Answer + Verifier:** writes a cited answer ([1], [T1]), or "The documents do not cover this.". The verifier checks every claim. An unsupported answer goes back to Retrieval up to 2 times; after that it is returned with a note.

**Tools** (`src/askagent/tools/`).
- **CGPA:** uses the Rule 2.3 grade points from `data/tools/grade_points.json`. W, I, S and U are excluded from the GPA, as the rules say. Supports Rule 2.7 when the old grade is included in the given CGPA and the course credit weight is unchanged.
- **Dates:** add/drop, freeze and withdrawal deadlines from `data/tools/academic_calendar_2026.json`. Spring dates that no calendar prints are worked out from a rule and marked as derived:
  - add/drop closes at the end of week 2 (Rule 4.19)
  - withdrawal closes on the last day of makeup week (Rule 4.25)

**Offline mode.** `LLM_BACKEND=mock` (a rule-based fake LLM) plus `EMBED_BACKEND=hash` run the whole graph without a key. The 17 tests in `tests/` use this mode. They check the tools against the rules, the chunking, and every route end to end.

**Still to do.**
1. Tune prompts against the documented live failures and validate changes on fresh questions.
2. Independently score ten V3 answers using the generated worksheet. Live results and measured failure cases are included in the report.
3. Confirm the original source bundle and the scope of the conflicting FYP rules with the team.
4. Verify group registration in the course sheet. The offline backup walkthrough is available in docs/AskAgent-offline-demo.mp4.

## 4. Log

- **2026-11-22:** Read the brief. Chose Option 1. Drafted proposals for Track 1 (Corrective RAG) and Track 2 (HyDE).
- **2026-11-27:** Researched corpus sources for both tracks. Chose Track 1.
- **2026-12-01:**
  - Downloaded the sources; built and verified the 43-document website corpus.
  - Added the three 2026 calendars, bringing it to 46 documents.
  - Built the starter code, the tests and this repository.

- **2026-12-04:**
  - Expanded the benchmark to 30 questions with ten tool-assisted and four unanswerable cases.
  - Implemented Corrective RAG and added tests for its three decisions.
  - Added a version-comparison chart, human review worksheet, report draft and presentation draft.
