"""Generate sample resumes (PDF, DOCX, TXT) and a sample job description into ../samples.

Run from the project root:  python tools/make_samples.py
All people in the samples are fictional.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.demo_data import DEMO, EXTRA_SAMPLES  # noqa: E402

OUT = ROOT / "samples"
OUT.mkdir(exist_ok=True)

JD = """Frontend Engineer

We are looking for a Frontend Engineer with at least 3 years of experience to build fast, accessible
web applications.

Requirements
- Strong React, TypeScript and JavaScript skills
- Solid CSS and responsive design experience
- Experience writing unit and integration testing suites
- Experience consuming REST API services
- Daily use of Git and code review
- Commitment to web accessibility (WCAG)

Nice to have: Next.js, Storybook, CI/CD.
"""
(OUT / "job_description_frontend.txt").write_text(JD, encoding="utf-8")


def slug(name):
    return name.lower().replace(" ", "_")


def write_pdf(path, text):
    import pymupdf as fitz
    doc = fitz.open()
    page = doc.new_page()
    page.insert_textbox(fitz.Rect(50, 50, 545, 790), text, fontsize=10, fontname="helv")
    doc.save(str(path))


def write_docx(path, text):
    from docx import Document
    d = Document()
    for line in text.splitlines():
        d.add_paragraph(line)
    d.save(str(path))


everyone = DEMO + EXTRA_SAMPLES
for i, p in enumerate(everyone):
    base = OUT / f"{slug(p['name'])}"
    kind = ["pdf", "docx", "txt"][i % 3]
    if kind == "pdf":
        write_pdf(base.with_suffix(".pdf"), p["text"])
    elif kind == "docx":
        write_docx(base.with_suffix(".docx"), p["text"])
    else:
        base.with_suffix(".txt").write_text(p["text"], encoding="utf-8")
print("Samples written to", OUT)
