"""Build the AskAgent Track 1 (Campus Assistant) corpus.

Input : data/raw/  (files downloaded from nu.edu.pk on 2026-12-01)
Output: data/corpus/<doc_id>.md   one clean Markdown file per document
        data/metadata.csv         one row per document

Run from the repository root:  python corpus_build/scripts/build_corpus.py
Needs: pymupdf, beautifulsoup4, lxml, and the tesseract binary (FYP handbook OCR).
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from handbooks import split_chapters  # noqa: E402
from fyp import build as build_fyp  # noqa: E402
from html_pages import convert  # noqa: E402
from overrides import OVERRIDES, SPLICES  # noqa: E402
from calendars import build as build_calendars  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")  # repository root
RAW = os.path.join(ROOT, "corpus_build", "raw")  # downloaded source files (not in git)
OUT = os.path.join(ROOT, "data", "corpus")
RETRIEVED = "2026-12-01"
PUBLISHER = "FAST-NUCES (National University of Computer and Emerging Sciences)"

AR_URL = "https://nu.edu.pk/public/downloads/Academic_Rules_Handbook_2026.pdf"
SH_URL = "https://nu.edu.pk/public/downloads/Student_Handbook_2026.pdf"
FYP_URL = "https://nu.edu.pk/public/downloads/FYP-Handbook-2023.pdf"

# Student Handbook sections: key, readable title. None = excluded (reason in README).
SH_SECTIONS = {
    "CODE OF CONDUCT": ("code_of_conduct", "Code of Conduct"),
    "I - ACADEMIC RULES and REGULATIONS": None,  # one-paragraph pointer to the full rules
    "II - FINANCIAL RULES": ("02_financial_rules", "Section II: Financial Rules"),
    "III - DISCIPLINARY CONDUCT": ("03_disciplinary_conduct", "Section III: Disciplinary Conduct"),
    "IV - MIGRATION": ("04_migration", "Section IV: Migration"),
    "V - EXAMINATION RULES": ("05_examination_rules", "Section V: Examination Rules"),
    "VI – SEMESTER RULES": ("06_semester_rules", "Section VI: Semester Rules"),
    "VII - LIBRARY SERVICES AND RULES": ("07_library_services_and_rules", "Section VII: Library Services and Rules"),
    "VIII - COMPUTER LAB RULES": ("08_computer_lab_rules", "Section VIII: Computer Lab Rules"),
    "IX. STUDENT SOCIETIES ON CAMPUSES": ("09_student_societies", "Section IX: Student Societies on Campuses"),
    "X. STUDENT FACILITIES AT CAMPUSES": ("10_student_facilities", "Section X: Student Facilities at Campuses"),
    "XI. Policy on Retake Examination": None,  # same text as Academic Rules chapter 9
    "XII. Policy on Generative AI Based Tools": None,  # same text as Academic Rules chapter 10
}

# Printed page numbers where a section skips pages or adds transcribed tables
FYP_PAGES = {"fyp_05_process": "14-15, 21-28", "fyp_06_evaluation": "29-31", "fyp_08_report_format": "33, 36-40"}

PROGRAMS = ["BBA", "BS_AF", "BS_AI", "BS_BA", "BS_CE", "BS_CS", "BS_CV", "BS_CY", "BS_DS", "BS_EE",
            "BS_FinTech", "BS_SE"]


def apply_fixes(source_id, chapter, body):
    if (source_id, chapter) in OVERRIDES:
        return OVERRIDES[(source_id, chapter)]
    for start, end, repl in SPLICES.get((source_id, chapter), []):
        i = body.index(start)
        j = body.index(end, i)
        body = body[:i] + repl + body[j:]
    return body


def page_range(pages, offset):
    lo, hi = pages[0] - offset, pages[-1] - offset
    return str(lo) if lo == hi else f"{lo}-{hi}"


def write_doc(rows, doc_id, title, body, meta):
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    header = f"# {title}\n\nSource: {meta['source_title']}" + (f", {meta['section']}" if meta.get("section") else "")
    header += f" ({meta['document_date']})\n\n"
    path = os.path.join("data", "corpus", f"{doc_id}.md")
    with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
        f.write(header + body + "\n")
    rows.append({"doc_id": doc_id, "title": title, "publisher": PUBLISHER, **meta,
                 "retrieved_on": RETRIEVED, "file_path": path, "word_count": len(body.split())})


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    rows = []

    # 1. Undergraduate Academic Rules and Regulations 2026 (text PDF), one doc per chapter
    chapters = split_chapters(os.path.join(RAW, "FAST_Academic_Rules_Handbook_2026.pdf"),
                              "Undergraduate Academic Rules and Regulations 2026", 18, 7, 12)
    for title, body, pages in chapters:
        num, name = title.split(". ", 1)
        body = apply_fixes("academic_rules_2026", title, body)
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        write_doc(rows, f"ar2026_ch{int(num):02d}_{slug}",
                  f"FAST Undergraduate Academic Rules 2026, Chapter {num}: {name}", body, {
                      "source_title": "Undergraduate Academic Rules and Regulations 2026",
                      "source_url": AR_URL, "section": f"Chapter {num}: {name}",
                      "pages": page_range(pages, 6), "document_date": "2026-06",
                      "doc_type": "handbook_chapter", "extraction": "PDF text layer"})

    # 2. Student Handbook 2026 (text PDF), one doc per section, minus pointer/duplicates
    sections = split_chapters(os.path.join(RAW, "FAST_Student_Handbook_2026.pdf"), "Student Handbook 2026", 14, 9)
    for title, body, pages in sections:
        spec = SH_SECTIONS[title]
        if spec is None:
            continue
        key, name = spec
        body = apply_fixes("student_handbook_2026", title, body)
        write_doc(rows, f"sh2026_{key}", f"FAST Student Handbook 2026, {name}", body, {
            "source_title": "Student Handbook 2026", "source_url": SH_URL, "section": name,
            "pages": page_range(pages, 8), "document_date": "2026-06",
            "doc_type": "handbook_section", "extraction": "PDF text layer"})

    # 3. BS Final Year Project Handbook 2023 (mostly scanned), one doc per section
    for key, title, body, pages in build_fyp(os.path.join(RAW, "FAST_FYP_Handbook_2023.pdf")):
        scanned = [p for p in pages if p <= 38]
        method = "OCR (Tesseract 5)" if len(scanned) == len(pages) else (
            "PDF text layer" if not scanned else "OCR (Tesseract 5) + PDF text layer")
        if key in ("fyp_05_process", "fyp_06_evaluation"):
            method += "; tables transcribed from page images"
        write_doc(rows, key.replace("fyp_", "fyp2023_", 1), f"FAST BS Final Year Project Handbook 2023, Section {title}",
                  body, {"source_title": "BS Final Year Project Handbook 2023", "source_url": FYP_URL,
                         "section": f"Section {title}", "pages": FYP_PAGES.get(key) or page_range(pages, 3),
                         "document_date": "2023-10", "doc_type": "handbook_section", "extraction": method})

    # 4. Web pages
    t, body = convert(os.path.join(RAW, "FAST_Fee_Structure_2026-27.html"))
    write_doc(rows, "web_fee_structure_2026_27", "FAST Fee Structure 2026-27", body, {
        "source_title": "Fee Structure (nu.edu.pk)", "source_url": "https://nu.edu.pk/Admissions/FeeStructure",
        "section": "", "pages": "", "document_date": "2026-27 academic year",
        "doc_type": "web_page", "extraction": "HTML main content"})
    t, body = convert(os.path.join(RAW, "FAST_Admission_Schedule_2026.html"))
    write_doc(rows, "web_admission_schedule_2026", "FAST Admission Schedule 2026 (Tentative)", body, {
        "source_title": "Admission Schedule (nu.edu.pk)", "source_url": "https://nu.edu.pk/Admissions/Schedule",
        "section": "", "pages": "", "document_date": "2026-12-01 (page 'Updated on' date)",
        "doc_type": "web_page", "extraction": "HTML main content"})
    for p in PROGRAMS:
        t, body = convert(os.path.join(RAW, f"FAST_Program_{p}.html"))
        url_code = f"BS({p[3:]})" if p.startswith("BS_") else p
        write_doc(rows, f"web_program_{p.lower()}", f"FAST Programme: {t}", body, {
            "source_title": f"{url_code} Program Details (nu.edu.pk)",
            "source_url": f"https://www.nu.edu.pk/Program/{url_code}", "section": "", "pages": "",
            "document_date": f"current as of {RETRIEVED}", "doc_type": "program_page",
            "extraction": "HTML main content"})

    # 5. 2026 academic calendars (provided by a student; not on the public website)
    for doc_id, title, body, meta in build_calendars(RAW):
        write_doc(rows, doc_id, title, body, {**meta, "publisher": PUBLISHER, "section": "", "pages": ""})

    fields = ["doc_id", "title", "publisher", "source_title", "source_url", "section", "pages",
              "document_date", "retrieved_on", "doc_type", "extraction", "file_path", "word_count"]
    with open(os.path.join(ROOT, "data", "metadata.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} documents, {sum(r['word_count'] for r in rows):,} words")


if __name__ == "__main__":
    main()
