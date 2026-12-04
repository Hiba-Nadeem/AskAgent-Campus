# Corpus handover: what to check before moving on

## December 4 audit

- The benchmark now has 30 questions. All listed source IDs resolve to local documents, and all ten expected tool outputs were reproduced from their recorded arguments. The four refusal questions describe gaps in the snapshot. [Benchmark](askagent/data/testset/testset.csv)
- The official fee page confirms the snapshot’s BS tuition, refundable security deposit and refund schedule. [FAST fee structure](https://nu.edu.pk/Admissions/FeeStructure)
- The official BS CS page confirms 103 earned credits and a CGPA of at least 2.0 for FYP-I. The local 2023 handbook gives 100 credits. The local academic rules also tie eligibility to degree progress and warning status. The applicable rule by batch remains open. [FAST BS CS programme](https://nu.edu.pk/Program/BS%28CS%29)
- FAST publishes a tentative schedule with general Spring 2027 term and exam dates. The Lahore makeup-week date is still missing, and the public page and detailed plans differ on Fall results and summer withdrawal. The team still needs to confirm scope and precedence. [FAST academic calendar](https://nu.edu.pk/Student/Calender)
- The original source bundle is absent from the workspace. The course team still needs access to the circulated files for independent comparison.

The corpus is a good starting point for the FAST-NUCES Campus Assistant. It brings together academic rules, the student and FYP handbooks, programme pages, fees, admissions and academic calendars. The metadata and notes on extraction, cleaning and known inconsistencies are also useful. There is no need to start again or replace documents just because they are from different years.

Before we rely on the corpus, we should check that its content is accurate, relevant to the questions we want to support, and clear about when and to whom each source applies. RAG depends on the evidence it retrieves: a well-formed answer can still be wrong if the underlying information is incorrect, incomplete or from the wrong semester.

## 1. Gather and preserve the originals

- [ ] Share or retain the original PDFs, calendar files and web-page snapshots used to create the corpus, including the calendars circulated to students.
- [ ] Make sure each cleaned file can be traced back to its original source and, where possible, the relevant page or section.
- [ ] Record the title, publisher or origin, source link or location, publication or effective date if known, and date accessed. Record campus, programme, batch and semester where relevant. An access date is not necessarily a publication date.
- [ ] Keep the originals in an agreed accessible location so the team can verify the text and reproduce the build. Record where internally circulated material came from.

The existing `askagent/data/metadata.csv` and `askagent/corpus_build/CORPUS_README.md` are useful starting points.

## 2. Check important facts against the originals

- [ ] Compare the cleaned text with the original sources, prioritising GPA and repeat-course rules, attendance, withdrawal and freeze rules, fees and refunds, FYP eligibility and evaluation, and calendar deadlines.
- [ ] Pay particular attention to scanned/OCR material and manually transcribed tables and calendars. Check numbers, dates, conditions and exceptions, not only headings.
- [ ] Record what was checked, against which source and page, and any corrections or unresolved questions. Retain the source wording when its meaning is uncertain rather than guessing.

The existing verification report is valuable, but the team should be able to inspect the source material behind its results. A focused manual audit of high-impact facts is a practical next step; it does not claim to verify every line of the corpus.

## 3. Check dates and applicability

Different source years are acceptable. The important question is whether a source applies to the question being answered.

- **Rules and policies:** An older official handbook can remain useful if it is still applicable. Look for newer versions or amendments; do not assume a rule changed just because its document is older.
- **Calendars, fees and admissions:** These are time-sensitive. Label the relevant year, semester, campus and programme as applicable. A Fall 2026 calendar supports questions about Fall 2026; it does not establish a later semester's deadline.
- **Programme and degree requirements:** Check whether requirements depend on programme, campus or student batch.
- **Missing or uncertain current information:** Record the gap. An answer should identify the period covered or say that the requested current information is unavailable rather than imply an older figure is current.

In particular, investigate the difference already noted in the corpus documentation: the 2023 FYP handbook states a 100-credit-hour eligibility figure, while some newer programme pages give different figures. Check the exact context and applicability of each statement, and confirm with the department or FYP coordinator if needed. Record the resolution or remaining uncertainty; do not silently choose one.

## 4. Check coverage using student questions

Write a representative set of 20–30 realistic questions, then find the exact source passage that answers each one. Include questions about:

- GPA, academic standing, attendance and repeat courses.
- Registration, add/drop, withdrawal and semester freeze.
- Exams and assessment.
- Programme study plans, credit hours and graduation requirements.
- Fees, refunds and admissions.
- FYP eligibility, process and assessment.
- Semester dates and deadlines for the campuses and periods we intend to support.

For each question, record the source and page or section and mark it **covered and checked**, **covered but needs confirmation**, or **missing**. If an important topic is missing, look for a relevant official FAST source. If no reliable source is available, document the gap and keep that question outside the supported coverage until evidence is available.

## 5. Agree on the corpus snapshot before moving on

We are ready to use the corpus for the next stage when:

- [ ] Originals are accessible and the cleaned files have traceable source metadata.
- [ ] High-impact rules, numbers and dates have been checked against the originals and identified extraction errors corrected.
- [ ] The known FYP discrepancy has been investigated and its resolution or remaining uncertainty recorded.
- [ ] Representative student questions have been checked, and important gaps have either been filled or documented.
- [ ] We have agreed which campuses, programmes and periods this initial corpus supports.

This does not mean the corpus must answer every possible FAST question or contain every future calendar. Treat it as a dated snapshot: add newer official material when available, retain the relevant older material, and record changes so the team knows which corpus version it is using.
