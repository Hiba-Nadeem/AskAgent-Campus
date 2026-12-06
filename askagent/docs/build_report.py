"""Build docs/REPORT.pdf from docs/REPORT.md (Part E).

    pip install markdown
    python docs/build_report.py

Markdown -> HTML with print styling -> PDF through Microsoft Edge or Chrome in headless mode.
Check the page count: the brief allows at most 6 pages.
"""
import re
import shutil
import subprocess
from pathlib import Path

import markdown

DOCS = Path(__file__).resolve().parent
SRC, HTML, PDF = DOCS / "REPORT.md", DOCS / "REPORT.html", DOCS / "REPORT.pdf"

CSS = """
@page { size: A4; margin: 16mm 17mm 16mm 17mm; }
body { font-family: Calibri, Carlito, 'Segoe UI', Arial, sans-serif; font-size: 10.2pt; line-height: 1.32; color: #191919; }
h1 { font-size: 17pt; margin: 0 0 2pt; } .subtitle { font-size: 10.5pt; color: #555; margin: 0 0 8pt; }
h2 { font-size: 12.5pt; margin: 11pt 0 4pt; color: #1f3864; border-bottom: 1px solid #d9d9d9; padding-bottom: 1pt; }
p, li { margin: 3pt 0; } ul, ol { margin: 3pt 0; padding-left: 18pt; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0; font-size: 9pt; page-break-inside: avoid; }
th, td { border: 1px solid #c8c8c8; padding: 2.5pt 5pt; vertical-align: top; text-align: left; }
th { background: #dbe4f3; }
img { display: block; margin: 5pt auto; page-break-inside: avoid; }
figure { margin: 4pt 0; page-break-inside: avoid; } figcaption { font-size: 8.8pt; color: #555; text-align: center; }
code { font-family: Consolas, monospace; font-size: 8.8pt; }
"""


def to_html(md: str) -> str:
    front = re.match(r"---\n(.*?)\n---\n", md, flags=re.S)
    meta = dict(re.findall(r'(\w+): "(.*)"', front.group(1))) if front else {}
    md = md[front.end():] if front else md
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)  # drop authoring notes
    # ![caption](file){ width=55% }  ->  figure with caption and width
    md = re.sub(r"!\[(.*?)\]\((.*?)\)\{ width=(\d+)% \}",
                lambda m: f'<figure><img src="{m.group(2)}" style="width:{m.group(3)}%"><figcaption>{m.group(1)}</figcaption></figure>', md)
    body = markdown.markdown(md, extensions=["tables"])
    head = f"<h1>{meta.get('title', '')}</h1><p class='subtitle'>{meta.get('subtitle', '')}</p>"
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{head}{body}</body></html>"


def browser() -> str:
    for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if Path(p).exists():
            return p
    for name in ("msedge", "google-chrome", "chromium", "chrome"):
        if shutil.which(name):
            return shutil.which(name)
    raise SystemExit("Edge or Chrome is needed to print the PDF. Open docs/REPORT.html and print it to PDF instead.")


def main():
    HTML.write_text(to_html(SRC.read_text(encoding="utf-8")), encoding="utf-8")
    subprocess.run([browser(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, capture_output=True, timeout=120)
    pages = len(re.findall(rb"/Type\s*/Page[^s]", PDF.read_bytes()))
    print(f"Saved {PDF} ({pages} pages{'; the brief allows at most 6' if pages > 6 else ''})")


if __name__ == "__main__":
    main()
