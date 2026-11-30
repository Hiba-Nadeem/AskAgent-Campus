"""Quality checks for the built corpus. Run from the project root after build_corpus.py.

1. Structure: 30+ documents, unique ids, files present, required metadata filled, no tiny docs.
2. Artifacts: leftover page headers/footers, Word errors, odd characters, broken table rows.
3. Fidelity: every paragraph of a text-layer PDF or HTML document must appear word-for-word
   (ignoring punctuation and spacing) in the source. Paragraphs that do not are listed so
   they can be checked by hand (they should only be hand-transcribed tables).
4. Overlap: near-duplicate document pairs.
5. Key facts: values a test set will rely on are present exactly.
"""
import csv
import os
import re
import sys
from itertools import combinations

import pymupdf
from bs4 import BeautifulSoup, Comment

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")  # repository root
RAW = os.path.join(ROOT, "corpus_build", "raw")  # downloaded source files (not in git)


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    s = s.replace("ﬁ", "fi").replace("ﬂ", "fl")
    s = " ".join(re.findall(r"[a-z0-9]+", s.lower()))
    return re.sub(r"\b(\d+) (st|nd|rd|th)\b", r"\1\2", s)  # "3 rd" (superscript) == "3rd"


def pdf_text(name, title):
    """Source text in reading order with page headers, footers and page numbers removed."""
    sys.path.insert(0, os.path.dirname(__file__))
    from pdf_lines import pdf_pages
    from handbooks import HEADER, is_footer
    keep = []
    for lines in pdf_pages(os.path.join(RAW, name)):
        for ln in lines:
            t = ln["text"].strip()
            if t == HEADER or is_footer(t, title) or re.fullmatch(r"\d+|[ivxIVX]+", t):
                continue
            keep.append(t)
    return norm(" ".join(keep))


def html_text(name):
    soup = BeautifulSoup(open(os.path.join(RAW, name), encoding="utf-8").read(), "lxml")
    c = soup.select_one("div.main-content div.content")
    for x in c.find_all(string=lambda s: isinstance(s, Comment)):
        x.extract()
    return norm(c.get_text(" "))


def main():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "metadata.csv"), encoding="utf-8")))
    problems = []

    # 1. structure
    ids = [r["doc_id"] for r in rows]
    print(f"[structure] {len(rows)} documents")
    if len(rows) < 30:
        problems.append("fewer than 30 documents")
    if len(set(ids)) != len(ids):
        problems.append("duplicate doc_id")
    for r in rows:
        for k in ("title", "source_url", "document_date", "retrieved_on", "file_path"):
            if not r[k].strip():
                problems.append(f"{r['doc_id']}: empty {k}")
        if not os.path.exists(os.path.join(ROOT, r["file_path"])):
            problems.append(f"{r['doc_id']}: file missing")
        if int(r["word_count"]) < 40:
            problems.append(f"{r['doc_id']}: only {r['word_count']} words")

    docs = {r["doc_id"]: open(os.path.join(ROOT, r["file_path"]), encoding="utf-8").read() for r in rows}

    # 2. artifacts
    bad = [
        (r"NATIONAL UNIVERSITY OF COMPUTER AND EMERGING", "page header"),
        (r"(Student Handbook|Rules and Regulations|Project Handbook) 20\d\d\s*\|", "page footer"),
        (r"Error! Bookmark", "Word error"),
        (r"[�]", "bad character"),
        (r"^\s*\d{1,2}\s*$", "stray page number"),
        (r"\b(\d) (st|nd|rd|th)\b", "split ordinal"),
        (r"[a-z]- [a-z]", "split hyphenated word"),
        (r"^[a-z]\)\s*\|", "list marker in table cell"),
    ]
    for doc_id, text in docs.items():
        for pat, label in bad:
            for m in re.finditer(pat, text, flags=re.M):
                problems.append(f"{doc_id}: {label}: {text[max(0, m.start()-30):m.end()+30]!r}")

    # 3. fidelity
    sources = {
        "ar2026_": pdf_text("FAST_Academic_Rules_Handbook_2026.pdf", "Undergraduate Academic Rules and Regulations 2026"),
        "sh2026_": pdf_text("FAST_Student_Handbook_2026.pdf", "Student Handbook 2026"),
        "web_fee": html_text("FAST_Fee_Structure_2026-27.html"),
        "web_admission": html_text("FAST_Admission_Schedule_2026.html"),
    }
    for r in rows:
        if r["doc_id"].startswith("web_program_"):
            code = r["doc_id"][len("web_program_"):]
            fname = "FAST_Program_BBA.html" if code == "bba" else f"FAST_Program_BS_{ {'fintech': 'FinTech'}.get(code[3:], code[3:].upper()) }.html"
            sources[r["doc_id"]] = html_text(fname)
    checked = unmatched = 0
    hand_checked = []
    for doc_id, text in docs.items():
        src = next((v for k, v in sources.items() if doc_id.startswith(k)), None)
        if src is None:
            continue  # FYP handbook: OCR, checked visually against page images
        body = text.split("\n\n", 2)[2]  # drop title + source line
        for para in body.split("\n\n"):
            para = re.sub(r"^#+ ", "", para)
            lines = para.split("\n")
            # tables / lists: check each line separately, cell by cell for tables
            units = []
            for ln in lines:
                ln = re.sub(r"^(- |#### )", "", ln)
                ln = re.sub(r"^Total credit hours \(Semester \d\): ", "", ln)
                ln = re.sub(r": (\S+) credit hours$", r" \1", ln)
                units.extend(c for c in ln.split(" | ") if c.strip()) if " | " in ln else units.append(ln)
            for u in units:
                n = norm(u)
                if not n:
                    continue
                checked += 1
                if n not in src:
                    # PLO lines are "n. name: text" built from three cells
                    parts = [norm(x) for x in re.split(r"^\d+\. |: ", u) if x.strip()]
                    if parts and all(p in src for p in parts):
                        continue
                    unmatched += 1
                    hand_checked.append(f"{doc_id}: {u[:110]}")
    # passages transcribed by hand from page images (scripts/overrides.py) cannot match the scrambled text layer
    transcribed = [h for h in hand_checked if h.startswith(("ar2026_ch09_", "sh2026_07_"))]
    other = [h for h in hand_checked if h not in transcribed]
    print(f"[fidelity] {checked} text units checked against source, {unmatched} not found verbatim "
          f"({len(transcribed)} in hand-transcribed tables, {len(other)} other)")
    for h in other:
        print("   check ->", h)

    # 4. overlap
    def shingles(t, k=8):
        w = norm(t).split()
        return {" ".join(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}
    sh = {d: shingles(t) for d, t in docs.items()}
    pairs = []
    for a, b in combinations(docs, 2):
        if sh[a] and sh[b]:
            j = len(sh[a] & sh[b]) / len(sh[a] | sh[b])
            if j > 0.5:
                pairs.append((round(j, 2), a, b))
    print(f"[overlap] {len(pairs)} document pairs with >50% shared 8-word spans")
    for p in sorted(pairs, reverse=True)[:15]:
        print("  ", p)

    # 5. key facts
    corpus = "\n".join(docs.values())
    facts = [
        "A+ | 4.00 | C+ | 2.33", "B- | 2.67 | F | 0.00",
        "4.25 The deadline to withdraw from a course is the last day of the makeup week of every semester.",
        "Absence of a maximum of 20% of the total attendance may be condoned",
        "5.4 Minimum CGPA required to avoid academic warning is 2.00",
        "BBA / BS | Rs. 12,000", "Upto 15th day of commencement of classes | 80% Fee Refund",
        "Commencement of classes | Aug 17 (Mon)", "6.6 A student will be allowed to repeat a maximum of 2 courses",
        "Undergraduate | 04 | 02 | 02 Weeks | PKR 10/item/day | PKR 5,000",
        "Proposal Defense | 10 %", "Supervisor(s) | 35-60 %",
        "Registration in “Final Year Project-I” is allowed provided the student has earned at least 103 credit hours",
        "17 | Deadline for the Withdrawal from Courses | 11 Dec 2026 (Fri)", "5 | 1 | First Day of Classes | 17 Aug 2026 (Mon)",
        "9 | 8 | Deadline for withdrawal from courses | 7-Aug-2026 (Fri)", "18-20 | 18-May | 06-Jun(Sat) | Final Exams",
    ]
    for f in facts:
        if f not in corpus:
            problems.append(f"key fact missing: {f}")
    print(f"[facts] {len(facts) - sum('key fact missing' in p for p in problems)}/{len(facts)} key facts present")

    print(f"\n{len(problems)} problems")
    for p in problems:
        print("  -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
