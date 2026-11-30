"""Turn the two FAST handbooks into one clean Markdown file per chapter."""
import re
from pdf_lines import pdf_pages

HEADER = "NATIONAL UNIVERSITY OF COMPUTER AND EMERGING SCIENCES"
ITEM_START = re.compile(
    r"^([A-Z]\.\s|[a-z]\.\s|[ivx]+\.\s|\d+\.\d+(\.\d+)?\b|[a-z]\)|\([a-z]\)|[ivx]+\)|\([ivx]+\)|•|▪|●|-\s|\d+\)\s|\d+\.\s)"
)
CAMPUS_HEAD = re.compile(r"[A-Z][A-Za-z-]+(?: [A-Z][A-Za-z-]+)? Campus")
LABEL_START = re.compile(r"^[A-Z][A-Za-z]+(?: (?:of|and|for|the|[A-Z][A-Za-z]+)){0,3}:( |$)")  # "Cheating: ..."


def is_footer(text, title):
    t = text.replace(" ", "")
    return title.replace(" ", "") in t and len(text) < len(title) + 12


def looks_like_heading(text, prev_text, short=True):
    if not short:
        return False
    if len(text) > 70 or text.endswith((".", ",", ";", ":")) or " | " in text or "=" in text:
        return False
    if ITEM_START.match(text):
        return False
    if not text[:1].isupper():
        return False
    words = text.split()
    if len(words) > 10:
        return False
    if words[-1].lower() in {"the", "of", "and", "or", "to", "a", "an", "in", "for", "following", "with", "by", "on", "at", "from", "is", "are"}:
        return False
    # a heading follows the end of a sentence (or the start of a chapter)
    return prev_text is None or prev_text.rstrip().endswith((".", ":", ")")) or prev_text.startswith("#")


def reflow(lines):
    """lines: list of (text, kind) where kind in {'h3','text'} -> markdown string."""
    paras, cur = [], ""
    for text, kind in lines:
        if kind == "h3":
            if cur:
                paras.append(cur)
            paras.append("### " + text)
            cur = ""
            continue
        m = re.match(r"^([a-z]\)|\([a-z]\)|[ivx]+\)|\d+\)|\d+\.|[a-z]\.|[ivx]+\.|\d+\.\d+|•|▪|●|o|-)\s*\|\s*", text)
        if m:  # list marker separated from its text by a wide gap
            text = m.group(1) + " " + text[m.end():]
        if " | " in text:  # table row: keep as its own line
            if cur:
                paras.append(cur)
                cur = ""
            paras.append(text)
            continue
        intro = text.endswith(":") and len(text) < 60 and cur.endswith((".", ":"))
        if ITEM_START.match(text) or not cur or LABEL_START.match(text) or intro:
            if cur:
                paras.append(cur)
            cur = text
        else:
            if cur.endswith("-") and not cur.endswith(" -") and re.search(r"[a-z]-$", cur):
                cur = cur + text  # word broken by hyphen at line end
            else:
                cur = cur + " " + text
    if cur:
        paras.append(cur)
    # superscript ordinals extracted as "3 rd" -> "3rd"
    paras = [re.sub(r"\b(\d+) (st|nd|rd|th)\b", r"\1\2", p) for p in paras]
    # words split around a hyphen at a line break: "fact- checked" -> "fact-checked"
    paras = [re.sub(r"([A-Za-z])- ([a-z])", r"\1-\2", p) for p in paras]
    # Word cross-reference errors left in the PDF
    paras = [p.replace("Error! Bookmark not defined.", "") for p in paras]
    # blank line between paragraphs, but keep consecutive table rows together
    out = []
    for p in paras:
        if out and " | " in p and " | " in out[-1]:
            out[-1] += "\n" + p
        else:
            out.append(p)
    return "\n\n".join(out)


def split_chapters(path, title, chapter_size, body_start_page, sub_size=None):
    pages = pdf_pages(path)
    chapters, cur_title, cur_lines, cur_pages = [], None, [], []
    prev_text = None
    pending_heading = []
    for pno, lines in enumerate(pages, start=1):
        if pno < body_start_page:
            continue
        right = max((l["x1"] for l in lines if l["size"] < chapter_size), default=0)
        for ln in lines:
            t = ln["text"].strip()
            if not t or t == HEADER or is_footer(t, title) or re.fullmatch(r"\d+|[ivxIVX]+", t):
                continue
            if ln["size"] >= chapter_size:
                pending_heading.append(t)
                continue
            if pending_heading:
                if cur_title:
                    chapters.append((cur_title, cur_lines, cur_pages))
                cur_title = " ".join(pending_heading)
                cur_lines, cur_pages = [], []
                pending_heading = []
                prev_text = "#"
            if cur_title is None:
                continue
            if pno not in cur_pages:
                cur_pages.append(pno)
            if sub_size and ln["size"] == sub_size:
                kind = "h3"
            elif CAMPUS_HEAD.fullmatch(t) or looks_like_heading(t, prev_text, short=ln["x1"] < right - 15):
                kind = "h3"
            else:
                kind = "text"
            cur_lines.append((t, kind))
            prev_text = "#" if kind == "h3" else t
    if cur_title:
        chapters.append((cur_title, cur_lines, cur_pages))
    return [(t, reflow(l), p) for t, l, p in chapters]


if __name__ == "__main__":
    import sys
    for t, body, p in split_chapters(*sys.argv[1:3], float(sys.argv[3]), int(sys.argv[4]),
                                     float(sys.argv[5]) if len(sys.argv) > 5 else None):
        print(f"==== {t} | pdf pages {p[0]}-{p[-1]} | {len(body.split())} words")
