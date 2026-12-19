"""Text extraction from uploaded resume files (PDF, DOCX, TXT)."""
from __future__ import annotations

import io
import re
from pathlib import Path

MAX_BYTES = 5 * 1024 * 1024
SUPPORTED = {".pdf", ".docx", ".txt"}


class ExtractionError(ValueError):
    """Raised with a user-readable message when a file cannot be read."""


def _clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _pdf(data: bytes) -> str:
    try:
        import pymupdf as fitz  # type: ignore
    except ImportError:  # older PyMuPDF
        import fitz  # type: ignore
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise ExtractionError("This PDF could not be opened. It may be damaged or corrupted.") from exc
    if getattr(doc, "needs_pass", False):
        raise ExtractionError("This PDF is password-protected. Remove the password and upload it again.")
    return "\n".join(page.get_text() for page in doc)


def _docx(data: bytes) -> str:
    try:
        from docx import Document
        doc = Document(io.BytesIO(data))
    except Exception as exc:
        raise ExtractionError("This DOCX file could not be opened. It may be damaged or not a Word document.") from exc
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells if c.text.strip()))
    return "\n".join(parts)


def extract_text(filename: str, data: bytes) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in SUPPORTED:
        raise ExtractionError(f"Unsupported file type '{ext or 'unknown'}'. Upload a PDF, DOCX or TXT file.")
    if not data:
        raise ExtractionError("The uploaded file is empty.")
    if len(data) > MAX_BYTES:
        raise ExtractionError("The file is larger than 5 MB.")
    if ext == ".pdf":
        text = _pdf(data)
    elif ext == ".docx":
        text = _docx(data)
    else:
        text = data.decode("utf-8", errors="replace")
    text = _clean(text)
    if len(text) < 30:
        raise ExtractionError(
            "No readable text was found. The file may be a scanned image (OCR is not enabled in this "
            "prototype). Upload a text-based PDF/DOCX or paste the resume text."
        )
    return text
