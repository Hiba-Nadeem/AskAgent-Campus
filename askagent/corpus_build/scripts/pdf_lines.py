"""Rebuild reading-order lines from PDF text spans (respects the cropbox).

Spans whose vertical centres are within `ytol` points are joined into one line,
left to right. This keeps rule numbers on the same line as their text and keeps
table rows together. Wide horizontal gaps (table columns) become " | ".
Each line carries its largest font size and whether it is bold, so headings can
be detected later.
"""
import pymupdf


def page_lines(page, ytol=3.0, col_gap=25):
    clip = page.rect
    spans = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"]
                if not t.strip():
                    continue
                r = pymupdf.Rect(s["bbox"])
                if not clip.contains(r.tl):
                    continue
                spans.append({
                    "x0": r.x0, "x1": r.x1, "yc": (r.y0 + r.y1) / 2,
                    "text": t, "size": round(s["size"], 1),
                    "bold": ("Bold" in s["font"] or "Black" in s["font"] or bool(s["flags"] & 16)),
                })
    spans.sort(key=lambda s: (s["yc"], s["x0"]))
    groups, cur, cur_y = [], [], None
    for s in spans:
        if cur and abs(s["yc"] - cur_y) > ytol:
            groups.append(cur)
            cur = []
        if not cur:
            cur_y = s["yc"]
        cur.append(s)
    if cur:
        groups.append(cur)
    out = []
    for g in groups:
        g.sort(key=lambda s: s["x0"])
        text, prev = "", None
        for s in g:
            if prev is not None:
                gap = s["x0"] - prev["x1"]
                if gap > col_gap:
                    text = text.rstrip() + "  |  "
                elif not text.endswith(" ") and not s["text"].startswith(" "):
                    text += " "
            text += s["text"]
            prev = s
        text = " ".join(text.split())
        out.append({
            "text": text,
            "size": max(s["size"] for s in g),
            "bold": all(s["bold"] for s in g if s["text"].strip()),
            "y": g[0]["yc"],
            "x1": max(s["x1"] for s in g),
        })
    return out


def pdf_pages(path, ytol=3.0):
    doc = pymupdf.open(path)
    return [page_lines(p, ytol) for p in doc]
