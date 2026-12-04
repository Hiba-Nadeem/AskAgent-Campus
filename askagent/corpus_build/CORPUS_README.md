# AskAgent corpus: Track 1, Campus Assistant (FAST-NUCES)

46 cleaned documents (about 36,000 words): 43 from FAST-NUCES's official public website and 3 official 2026 academic calendars circulated to students. Ready for chunking and embedding (Part A). Every document has a title, source URL and date in `data/metadata.csv`.

## Contents

| Path | What it is |
| --- | --- |
| `data/corpus/*.md` | One Markdown file per document. The first line is the title and the second gives the source and date. |
| `data/metadata.csv` | `doc_id, title, publisher, source_title, source_url, section, pages, document_date, retrieved_on, doc_type, extraction, file_path, word_count` |
| `corpus_build/ocr_cache/` | Tesseract output for the scanned FYP handbook pages, so a rebuild does not need OCR |
| `corpus_build/scripts/` | The build pipeline (`build_corpus.py`) and checks (`verify_corpus.py`) |
| `verification_report.txt` | Output of the last verification run |

## Documents

| Source | Docs | Split | Date |
| --- | --- | --- | --- |
| [Undergraduate Academic Rules and Regulations 2026](https://nu.edu.pk/public/downloads/Academic_Rules_Handbook_2026.pdf) | 10 | One per chapter | June 2026 |
| [Student Handbook 2026](https://nu.edu.pk/public/downloads/Student_Handbook_2026.pdf) | 10 | One per section | June 2026 |
| [BS Final Year Project Handbook 2023](https://nu.edu.pk/public/downloads/FYP-Handbook-2023.pdf) | 9 | One per section | October 2023 |
| [Fee Structure](https://nu.edu.pk/Admissions/FeeStructure) | 1 | Whole page | 2026-27 |
| [Admission Schedule](https://nu.edu.pk/Admissions/Schedule) | 1 | Whole page | Updated 01-Dec-2026 |
| BS/BBA programme pages, for example [BS(DS)](https://www.nu.edu.pk/Program/BS(DS)) | 12 | One per programme | Retrieved 2026-12-01 |
| Fall 2026 Academic Plan (Controller of Examinations) | 1 | Whole plan | 10 Aug 2026 |
| Spring 2026 Schedule for Quizzes & Exams (Lahore campus) | 1 | Whole schedule | Saved 30 Dec 2025 |
| Summer 2026 Academic Plan and Rules for Summer Semester | 1 | Whole plan | 13 May 2026 |

The website files were downloaded from nu.edu.pk on 2026-12-01. The three calendars are not posted publicly. They were circulated to students, and their `source_url` in `metadata.csv` points to the local file in `corpus_build/raw/`. Say this in the report.

## How it was cleaned

- **Text PDFs** (Academic Rules, Student Handbook): lines were rebuilt from word positions, so rule numbers stay attached to their text and table rows stay together. Page headers, footers, page numbers and tables of contents were removed. Paragraphs were rejoined, superscript ordinals fixed ("3 rd" became "3rd"), and Word "Error! Bookmark not defined." text removed.
- **Scanned PDF** (FYP handbook, 2023): pages 3 to 38 are images. They were OCR'd at 300 dpi, then common OCR slips were corrected and roman-numeral lists renumbered. The text was spell-checked, and no OCR misspellings remain.
- **Tables the PDF text layer scrambles** were transcribed by hand from the page images (`corpus_build/scripts/overrides.py` and `corpus_build/scripts/fyp.py`):
  - the retake examination table (Academic Rules, chapter 9)
  - the library loan table and the information-literacy topics (Student Handbook, section VII)
  - the FYP-1 milestones, the FYP-2 schedule and the evaluation weights (FYP handbook)
- **Calendars**: the Fall 2026 plan (image) and the Summer 2026 plan (scanned PDF) were transcribed by hand. The Spring 2026 schedule was parsed straight from the Excel file. Every date printed with a weekday was checked against the real calendar.
- **Web pages**: only the main content was kept, with no menus or footer. The admission schedule page has an old, commented-out schedule table in its HTML, and it was dropped. Programme study plans became one "Semester N" block each, with a course list and credit hours.

## Left out, on purpose

| Item | Why |
| --- | --- |
| Student Handbook XI (Retake Examination) and XII (Generative AI policy) | Same text as Academic Rules chapters 9 and 10 (82% and 99.9% word overlap). Duplicates would crowd retrieval. |
| Student Handbook I (Academic Rules) | One paragraph pointing to the full rules document |
| FYP handbook: preface, acknowledgements, sample title page and declaration templates, fill-in forms | No rules or policy content |
| FYP handbook Tables 1a and 1b (sample week-by-week deliverables, printed pages 15 to 20) | Long, multi-page tables that OCR garbles. Table 2 and the FYP-2 schedule cover the same milestones. |

## Verification (`python corpus_build/scripts/verify_corpus.py`)

- 46 documents, unique IDs, metadata complete, no document under 40 words
- No leftover headers, footers, page numbers, bad characters or split words
- 2,256 lines and table cells from the text PDFs and web pages compared word for word with the source. All match except:
  - the 36 hand-transcribed table cells, which were checked against the page images instead
  - one paragraph where the Word error text was removed
- 17 key facts a test set will rely on (grade points, withdrawal deadlines, fees, refund schedule, FYP weights, calendar dates and others) are present exactly

## Things in FAST's own documents to know about

These are in the sources, not extraction errors, so they are kept as published. They make good failure cases for Part D.

- **FYP eligibility:** the FYP handbook (2023) says 100 credit hours. The 2026 programme pages say 103, or 106 to 108 for engineering programmes.
- **Cyber Security degree:** the programme page says 137 credit hours are needed to graduate, but its credit breakdown table totals 134.
- **Data Science notes:** the programme page's "Note 1" says 137 credit hours, but its credit breakdown table totals 134.
- **Fee page:** the late registration, freeze and withdrawal fee is written as "5,000", without "Rs.".
- **Fall 2026 plan:** "Second Feedback of Faculty/Courses, 01 Dec 2026 (Mon)". 1 Dec 2026 is a Tuesday.
- **Spring 2026 schedule:** Eid ul Azha is listed as "Saturday - Sunday, 27-28 May". Those dates fall on Wednesday and Thursday.
- **Spring 2026 schedule:** Eid ul-Fitr is listed as "Saturday - Sunday, 21-25 March", which is a five-day range.

## Still missing

- **Lahore Spring 2027 makeup week:** the corpus has no date. FAST?s public tentative schedule lists general term dates and leaves the makeup week unspecified. [FAST academic calendar](https://nu.edu.pk/Student/Calender). The date tool covers Spring, Summer and Fall 2026. The Spring 2026 file is a Lahore quiz and exam schedule, so it has no add/drop, freeze or withdrawal dates. For Spring, the tool can apply Rule 4.25 (withdrawal closes on the last day of makeup week, 15 May 2026).
- **HEC national policies** (Undergraduate Education Policy, National Fee Refund Policy) are optional extras. They were not downloadable here.

## Rebuild

```bash
pip install -r requirements.txt
# put the 20 source files in corpus_build/raw/ (names as in corpus_build/scripts/build_corpus.py and corpus_build/scripts/calendars.py)
python corpus_build/scripts/build_corpus.py
python corpus_build/scripts/verify_corpus.py
```
