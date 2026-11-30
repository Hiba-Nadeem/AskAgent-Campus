"""Convert the saved nu.edu.pk pages to clean Markdown.

Only the page's main content block is kept (no menus, footer, scripts or
HTML comments; one page has an old, commented-out schedule table that must not
leak into the corpus). Tables become " | "-separated rows; row and column spans
are expanded so every row reads on its own. Programme study-plan tables become
one "Semester N" block each.
"""
import re
from bs4 import BeautifulSoup, Comment


def txt(el):
    t = el.get_text(" ", strip=True)
    t = t.replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip()


def table_rows(table):
    grid, spans = [], {}
    for tr in table.find_all("tr"):
        row, col = [], 0
        cells = tr.find_all(["td", "th"], recursive=False)
        ci = 0
        while ci < len(cells) or col in spans:
            if col in spans:
                text, left = spans[col]
                row.append(text)
                spans[col] = (text, left - 1) if left > 1 else None
                if spans[col] is None:
                    del spans[col]
                col += 1
                continue
            c = cells[ci]
            ci += 1
            text = txt(c)
            cs, rs = int(c.get("colspan", 1)), int(c.get("rowspan", 1))
            for k in range(cs):
                row.append(text if k == 0 else "")
                if rs > 1:
                    spans[col] = (text, rs - 1)
                col += 1
        row = [r for r in row]
        while row and row[-1] == "":
            row.pop()
        if any(row):
            grid.append(row)
    return grid


def study_plan(table):
    """A 'Semester N' table -> heading + one line per course + total."""
    lines, sem = [], None
    for tr in table.find_all("tr"):
        cells = [txt(c) for c in tr.find_all(["td", "th"])]
        if not any(cells) or cells[:3] == ["Sr. No", "Course Name", "Crdt Hrs."]:
            continue
        if len(cells) == 1 and cells[0].startswith("Semester"):
            sem = cells[0]
            lines.append(f"#### {sem}")
            continue
        if len(cells) == 2 and cells[0] == "Total":
            lines.append(f"Total credit hours ({sem}): {cells[1]}")
            continue
        if len(cells) == 3:
            name, ch = cells[1], cells[2]
            lines.append(f"- {name}: {ch.replace('*', '').strip()} credit hours")
    return "\n".join(lines)


def walk(node, out):
    for el in node.children:
        if isinstance(el, Comment) or not getattr(el, "name", None):
            if isinstance(el, str) and not isinstance(el, Comment) and el.strip() and node.name in ("div", "td"):
                out.append(re.sub(r"\s+", " ", el.strip()))
            continue
        name = el.name
        cls = el.get("class") or []
        if name in ("script", "style", "ol") and "breadcrumb" in cls or name in ("script", "style"):
            continue
        if name == "table":
            first = el.find("h5")
            if first and txt(first).startswith("Semester"):
                out.append(study_plan(el))
            else:
                rows = table_rows(el)
                if el.get("summary") == "Graduate Attributes":  # PLO table: "n | name | text"
                    out.append("\n".join(f"{r[0]}. {r[1]}: {r[2]}" for r in rows if len(r) >= 3))
                else:
                    out.append("\n".join(" | ".join(r) for r in rows))
            continue
        if name in ("h1", "h2", "h3", "h4", "h5") or "center-title" in cls:
            t = re.sub(r"\s*\(\s*Eligibility Criteria\s*\)", "", txt(el))
            if t:
                out.append("### " + t)
            continue
        if name == "p" or name == "li":
            for br in el.find_all("br"):
                br.replace_with("\u23ce")
            raw = re.sub(r"\s+", " ", el.get_text(" ").replace("\xa0", " "))
            t = "\n".join(l.strip() for l in raw.split("\u23ce"))
            t = re.sub(r"\n{2,}", "\n", t).strip()
            if t:
                out.append(t)
            continue
        if name in ("ul", "ol"):
            items = []
            for li in el.find_all("li", recursive=False):
                items.append(re.sub(r"\s+", " ", li.get_text(" ").replace("\xa0", " ")).strip())
            if name == "ol":
                out.append("\n".join(f"{i}. {t}" for i, t in enumerate(items, 1) if t))
            else:
                out.append("\n".join(f"- {t}" for t in items if t))
            continue
        if name in ("strong", "b") and node.name in ("div",):
            t = txt(el)
            if t:
                out.append(t)
            continue
        if name == "br":
            continue
        walk(el, out)


def convert(path):
    soup = BeautifulSoup(open(path, encoding="utf-8").read(), "lxml")
    content = soup.select_one("div.main-content div.content")
    for c in content.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()
    for bc in content.select("ol.breadcrumb, script, style"):
        bc.decompose()
    title_el = content.select_one("h2.captions")
    title = txt(title_el) if title_el else ""
    if title_el:
        title_el.decompose()
    out = []
    walk(content, out)
    body = "\n\n".join(b for b in out if b.strip())
    body = re.sub(r"\n{3,}", "\n\n", body)
    return title, body
