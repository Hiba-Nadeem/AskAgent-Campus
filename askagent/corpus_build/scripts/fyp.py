"""BS Final Year Project Handbook 2023 -> one Markdown file per section.

Pages 3-38 of the PDF are scanned images, so they are OCR'd with Tesseract
(300 dpi, --psm 6). Pages 39 onwards have a text layer and are read directly.
Tables that OCR cannot read reliably were transcribed from the page images.
Left out: preface, acknowledgements, sample title page / declaration templates,
the sample week-by-week deliverable plans (Tables 1a and 1b, pdf pages 18-23)
and the fill-in forms (pdf pages 47-62).
"""
import os
import re
import subprocess
import pymupdf

OCR_DIR = os.path.join(os.path.dirname(__file__), "..", "ocr_cache")

# Common Tesseract slips in this document, checked against the page images.
OCR_FIXES = [
    (r"\bil\.", "ii."), (r"\bili\.", "iii."), (r"\bvili\.", "viii."),
    (r"\bFY P", "FYP"), (r"FYPtype\(", "FYP type ("), (r"\bofthe\b", "of the"),
    (r"\bofa\b", "of a"), (r"\bisa\b", "is a"), (r"\bina\b", "in a"), (r"\bbea\b", "be a"),
    (r"\bAlist\b", "A list"), (r"\bIncase\b", "In case"), (r"\bIfcase\b", "In case"),
    (r"\bAcomprehensive\b", "A comprehensive"), (r"\bTherecommended\b", "The recommended"),
    (r"\bameter\b", "a meter"), (r"\bin8\"", "in 8th"),
    (r"FYP-—", "FYP —"), (r"Student —A", "Student — A"), (r"Supervisor —A", "Supervisor — A"),
    (r"\b(\d+)\"(?=\s*(?:-|week|semester))", lambda m: m.group(1) + {"1": "st", "2": "nd", "3": "rd"}.get(m.group(1)[-1] if not m.group(1).endswith(("11", "12", "13")) else "x", "th")),
    (r"\b12\"-14\"", "12th-14th"),
    (r"^e@? ", "- "), (r"^e ", "- "), (r"^([ivx]+\.)\s*\|\s*", r"\1 "),
    (r"^viii\.(?=\S)", "viii. "), (r"FYP—2", "FYP-2"), (r"(?<![.\d])\b(1[0-9]|[4-9])\"$", r"\1th"), (r"in 7\" semester", "in 7th semester"),
    (r"^Step 6\. ", "Step 6: "), (r"\bandv_ orking\b", "and working"),
]

FOOTER = re.compile(r"^(\d{2}\s+FAST-NUCES|FAST-NUCES\s+\S{1,3}|FAST-NUCES|\d{1,2})$")
HEADER = "BS Final Year Project Handbook 2023"


def page_text(doc, pno):
    """Text of 1-based page pno: OCR cache for scanned pages, text layer otherwise."""
    cache = os.path.join(OCR_DIR, f"p{pno:02d}.txt")
    if os.path.exists(cache):
        return open(cache).read()
    page = doc[pno - 1]
    if len(page.get_text().strip()) > 300:
        return page.get_text()
    page.get_pixmap(dpi=300).save("/tmp/_fyp.png")
    subprocess.run(["tesseract", "/tmp/_fyp.png", cache[:-4], "--psm", "6", "-l", "eng"],
                   capture_output=True, check=True)
    return open(cache).read()


def clean_lines(text):
    out = []
    for ln in text.splitlines():
        t = " ".join(ln.replace("ﬁ", "fi").replace("ﬀ", "ff").replace("ﬃ", "ffi").split())
        if not t or t == HEADER or FOOTER.match(t):
            continue
        for pat, rep in OCR_FIXES:
            t = re.sub(pat, rep, t)
        out.append(t)
    return out


ITEM = re.compile(r"^(\d+\.\s|\d+\.\d+\.?\s|[ivxIV]+\.\s|- |Step \d|Note|Chapter \d)")


KNOWN_HEADINGS = {"Authors' Declaration", "Abstract (optional) (50 to 125 words)", "Acknowledgments (if any)",
                  "Conclusions and/ or Recommendations", "Fonts, Type Styles", "Paper", "Students' Submission"}
SPEC_LINE = re.compile(r"^(Standard A4 size|Width:|Height:|Weight:)")
SMALL = {"a", "an", "the", "of", "and", "or", "for", "to", "in", "on", "with", "by", "if", "any"}


def title_case(t):
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'/&-]*", t) if w.lower() not in SMALL]
    return bool(words) and sum(w[0].isupper() for w in words) / len(words) >= 0.75


OUTLINE_START = re.compile(r"^(\d+(\.\d+)*\.?\s|Chapter \d|References$|Appendices$|and so on|- )")


def outline(lines):
    """Keep one outline entry per line, joining entries that wrapped onto a second line."""
    out = []
    for t in lines:
        if t.endswith("Report Format"):
            out.append("\n### " + t + "\n")
        elif OUTLINE_START.match(t) or not out or out[-1].endswith("\n"):
            out.append(t)
        elif out[-1].startswith(("There are", "Therefore", "given", "according")) or not OUTLINE_START.match(out[-1]):
            out[-1] += " " + t
        else:
            out[-1] += " " + t
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def reflow(lines, keep_lines=False):
    if keep_lines:
        return outline(lines)
    paras, cur = [], ""
    for t in lines:
        if t in KNOWN_HEADINGS:
            if cur:
                paras.append(cur)
            paras.append("### " + t)
            cur = ""
            continue
        if ("=" in t and len(t) < 60) or SPEC_LINE.match(t):  # formatting spec lines such as "Font = Arial"
            if cur:
                paras.append(cur)
            paras.append("- " + t)
            cur = ""
            continue
        if re.match(r"^(Step \d+(-[ab])?[:.]|\d\.\d [A-Z])", t):  # "Step 3: ...", "5.1 An Agile ..."
            if cur:
                paras.append(cur)
            paras.append("### " + t)
            cur = ""
            continue
        if paras and paras[-1].startswith("### ") and not cur and (paras[-1].count("(") > paras[-1].count(")")
                                                                  or t in ("Grades", "Evaluation)")):
            paras[-1] += " " + t  # heading wrapped onto a second line
            continue
        intro = t.endswith(":") and len(t) < 70 and cur.endswith(".")
        if intro:
            paras.append(cur)
            cur = t
            continue
        heading = (len(t) < 50 and not t.endswith((".", ",", ";")) and title_case(t)
                   and (not cur or cur.endswith((".", ":", ";", ")"))) and not ITEM.match(t))
        if heading or ITEM.match(t) or not cur:
            if cur:
                paras.append(cur)
            if heading:
                paras.append("### " + t.rstrip(":"))
                cur = ""
            else:
                cur = t
            continue
        if cur.endswith("-") and re.search(r"[a-z]-$", cur) and not re.search(r"(re|non|self|co)-$", cur):
            cur += t
        else:
            cur += " " + t
    if cur:
        paras.append(cur)
    paras = renumber_roman(paras)
    text = "\n\n".join(paras)
    return re.sub(r"([A-Za-z])- ([a-z])", r"\1-\2", text)


ROMANS = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii"]


def renumber_roman(paras):
    """OCR sometimes reads 'iii.' as 'ii.' or 'i.'; lists here always count up from i."""
    out, n = [], 0
    for p in paras:
        m = re.match(r"^([ivx]+)\. ", p)
        if m:
            orig = m.group(1)
            n = n + 1 if (out and re.match(r"^[ivx]+\. ", out[-1])) else 1
            expected = ROMANS[n - 1] if n <= len(ROMANS) else orig
            if orig != expected and {orig, expected} <= {"i", "ii", "iii"}:
                p = expected + ". " + p[m.end():]  # i/ii/iii are the only OCR confusions seen
            elif orig in ROMANS:
                n = ROMANS.index(orig) + 1
        out.append(p)
    return out


FYP1_MILESTONES = """### Table 2: List of Milestones for FYP-1

S. # | Description | Deadline
1 | Proposal Defense: Team, Logo, Team/ Company Name and Supervisor(s), Project Title; Problem Statement, Motivation, Expected Outcomes/ Use/ Impact of Software; Type of Project: R&D/ Development; Project Scope/ High Level Features; Tools/ Technologies/ Environment. Artifacts: FYP Proposal Document, Presentation Slides | 2nd week
2 | System Requirements Definition and Iteration Plan: System functions and features (Development FYP); Introduction and literature survey (R&D-based FYP). Submitted directly to Supervisor. | 5th week
3 | Poster: The group prepares a Poster of size 22.5" x 34.5", which is placed on open display and is evaluated by the Faculty Panels. | 7th week
4 | Mid Semester Evaluation: The Group submits a mid-semester report (in soft form) and delivers a presentation in front of a faculty panel | 8th week
5 | Report submission and working code demonstration to supervisors: The requirements have been described above in Table 1a. Demonstration given to the supervisor | 14th week
6 | Final Evaluation (Iterations amounting to 45% of the implementation work): Report, and Presentations/ Demonstrations in front of a faculty panel. | 15th week

Note:

- Exact due dates are announced at the start of a semester.
- Supervisor/ teams should have their internal deadlines in order to meet the external deadlines.
- All groups must follow the iterative approach"""

FYP2_PROCESS = """### FYP-2 Process

1. Those students who have passed FYP-1 register for the FYP-2 course on Flex and continue with their allotted FYPs.

2. The academic office provides the official list of registered students (in FYP-2) to the FYP coordinators.

3. The mid semester (pre-Job Fair) evaluation is held in the 8th week. Each group gives a demonstration of its FYP. The evaluation is done by the supervisor and the faculty panel.

4. The preparation for the job fair should be kept in mind as it is the earliest stage when recruitment process is initiated and it is possible to impress/ attract the companies by showcasing the students' capabilities. Hence, a working system should be ready by the 12th week. The FYP coordinators will notify in this regard giving a complete schedule of the event.

5. The final evaluation is held in the 15th week. A comprehensive FYP report (in soft form) is submitted before the presentation.

6. Each group submits the final FYP report (in soft form) and all other deliverables (also in soft form) in the 18th week to the FYP coordinators. The submitted report and deliverables should include the corrections and amendments proposed during the final evaluation.

7. The final report should follow the format specified by the university.

S. # | Description | Deadline
1 | Iteration plan and implementation of the iterations (Development FYP); Remaining part of implementation of the proposed approach and performance evaluation (R&D-based FYP) | 4th week
2 | Mid Semester/Pre-Job Fair Evaluation (1) | 7th week
3 | Remaining iterations (Development FYP) or Preliminary results in graphs/Tables form (R&D-based FYP) | 10th week
4 | Job Fair Evaluation (2): Working System; Iteration deliverables (Development FYP) or Presentable results (R&D-based FYP) | 10-12th week
5 | Final Presentation and Demonstration (3) | 15th week

8. Deliverables: The set of deliverables depends upon the nature of the project as follows:

9. Final Deliverables

i. Report (soft copy of the final report and the complete power point FYP presentation).

ii. Reference (reference material like articles, tool information etc.).

iii. Code (complete source code of the project).

iv. Application (It is strongly recommended that a web application-based FYP is hosted at an appropriate web-based platform. Similarly, for mobile application-based FYPs, either Android App Store or Apple App Store is recommended for hosting).

v. Demonstration (the executable in working order and a readme file containing the information about the software requirements (tools) and hardware requirements for the FYP as well as the instructions or the steps (Soft copy of the User manual) for running the FYP executable).

Note:

1. Exact due dates are announced at the start of a semester.

2. Supervisor/ teams should have their internal deadlines in order to meet the external deadlines"""

FYP_EVALUATION_TABLES = """A recommended guideline for the composition of the grade is as follows:

FYP-1 Evaluation Items

Evaluation | Weight
Proposal Defense | 10 %
Poster and Mid Semester (combined) | 40 %
Final | 50 %

FYP-2 Evaluation Items

Evaluation | Weight
Pre-Job Fair | 40 %
Final | 60 %

Evaluators' Weights for both FYP-1 and FYP-2

Evaluation | Weight
Supervisor(s) | 35-60 %
Faculty Panel (the entire panel is treated as examiner) | 40-65 %"""

# (doc_key, title, page ranges, manual blocks inserted after pages, keep_lines)
SECTIONS = [
    ("fyp_01_glossary", "1. Glossary", [7], {}, False),
    ("fyp_02_role_of_fyp_coordinators", "2. The Role of FYP Coordinators", list(range(8, 15)), {}, False),
    ("fyp_03_role_of_supervisor", "3. The Role of a Supervisor", [15], {}, False),
    ("fyp_04_fyp_offering", "4. Final Year Project Offering", [16], {}, False),
    ("fyp_05_process", "5. The Process", [17, 18] + list(range(24, 29)), {28: FYP1_MILESTONES + "\n\n" + FYP2_PROCESS}, False),
    ("fyp_06_evaluation", "6. Evaluation", [33, 34], {0: FYP_EVALUATION_TABLES}, False),
    ("fyp_07_poster_guidelines", "7. Guidelines for the Preparation of FYP Poster", [35, 36], {}, False),
    ("fyp_08_report_format", "8. Guidelines for FYP Report Format", [36, 39, 40, 41, 42, 43], {}, False),
    ("fyp_09_report_contents", "9. FYP Report Contents", [44, 45, 46], {}, True),
]


def cut(lines, start=None, stop=None):
    """Keep lines from the first one starting with `start` up to (not incl.) `stop`."""
    if start:
        i = next(i for i, l in enumerate(lines) if l.startswith(start))
        lines = lines[i:]
    if stop:
        j = next(j for j, l in enumerate(lines) if l.startswith(stop))
        lines = lines[:j]
    return lines


def build(path):
    doc = pymupdf.open(path)
    out = []
    for key, title, pages, manual, keep in SECTIONS:
        lines_by_page = {p: clean_lines(page_text(doc, p)) for p in pages}
        # trim pages that hold the end of one section and the start of the next
        if key == "fyp_05_process":
            lines_by_page[17] = cut(lines_by_page[17], start="The students are required")
            lines_by_page[18] = cut(lines_by_page[18], stop="A sample execution")
            lines_by_page[28] = cut(lines_by_page[28], stop="Table 2")
        if key == "fyp_06_evaluation":
            pass
        if key == "fyp_07_poster_guidelines":
            lines_by_page[35] = cut(lines_by_page[35], start="The FYP poster")
            lines_by_page[36] = cut(lines_by_page[36], stop="8. Guidelines")
        if key == "fyp_08_report_format":
            lines_by_page[36] = cut(lines_by_page[36], start="Title Page")
            lines_by_page[36] = [("followed by a blank page." if l.startswith("followed by a blank page") else l)
                                 for l in lines_by_page[36]]
        if key == "fyp_09_report_contents":
            lines_by_page[44] = cut(lines_by_page[44], start="There are two types")
        # drop the section's own title line (it becomes the document title)
        first = pages[0]
        if lines_by_page[first] and lines_by_page[first][0].startswith(title.split(" ")[0]) \
                and title.split(" ", 1)[1][:12] in " ".join(lines_by_page[first][:2]):
            lines_by_page[first] = lines_by_page[first][1:]
            if lines_by_page[first] and lines_by_page[first][0] in ("of FYP Poster", "Format"):
                lines_by_page[first] = lines_by_page[first][1:]
        if key == "fyp_01_glossary":
            entries = []
            for l in lines_by_page[7]:
                if " — " in l or not entries:
                    entries.append(l)
                else:
                    entries[-1] += " " + l
            lines_by_page[7] = ["- " + e for e in entries]
            keep = True
        # join all pages first so a sentence broken by a page break stays whole
        merged, blocks = [], []
        if 0 in manual:
            blocks.append(manual[0])
        for p in pages:
            merged.extend(lines_by_page[p])
            if p in manual:
                blocks.append(reflow(merged, keep_lines=keep))
                blocks.append(manual[p])
                merged = []
        if merged:
            blocks.append(reflow(merged, keep_lines=keep))
        body = "\n\n".join(b for b in blocks if b.strip())
        out.append((key, title, body, pages))
    return out
