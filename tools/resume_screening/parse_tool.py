"""
tools/resume_screening/parse_tool.py

Parses PDF or DOCX file bytes into raw plain text.
Dependencies (from your requirements.txt):
  - PyPDF2==3.0.1   → PDF parsing
  - zipfile (stdlib) + xml.etree (stdlib) → DOCX parsing (no python-docx needed)
  - filetype==1.2.0 → MIME sniffing as fallback
"""

import io
import zipfile
import logging
import xml.etree.ElementTree as ET
from pathlib import Path

logger = logging.getLogger(__name__)

# DOCX Word XML namespace
_WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _parse_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes using PyPDF2."""
    from PyPDF2 import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    text_parts = []
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text_parts.append(page_text)
    return "\n".join(text_parts)


def _parse_docx(file_bytes: bytes) -> str:
    """
    Extract text from DOCX bytes using stdlib zipfile + xml.etree.
    DOCX is a ZIP archive containing word/document.xml.
    No python-docx dependency needed.
    """
    paragraphs = []
    with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
        with z.open("word/document.xml") as doc_xml:
            tree = ET.parse(doc_xml)
            root = tree.getroot()

            # Walk all <w:p> (paragraph) elements
            for para in root.iter(f"{_WORD_NS}p"):
                runs = []
                for run in para.iter(f"{_WORD_NS}t"):
                    if run.text:
                        runs.append(run.text)
                line = "".join(runs).strip()
                if line:
                    paragraphs.append(line)

    return "\n".join(paragraphs)


def _sniff_extension(file_bytes: bytes, file_name: str) -> str:
    """
    Determine file extension from name, with filetype-sniffing as fallback.
    Uses filetype library (already in your requirements).
    """
    ext = Path(file_name).suffix.lower()
    if ext in (".pdf", ".docx", ".doc"):
        return ext

    # Fallback: sniff by magic bytes
    import filetype
    kind = filetype.guess(file_bytes)
    if kind:
        if kind.mime == "application/pdf":
            return ".pdf"
        if kind.mime in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword",
        ):
            return ".docx"

    return ext  # return whatever we have; will fail gracefully below


def parse_resume(file_bytes: bytes, file_name: str) -> str:
    """
    Parse a resume file (PDF or DOCX) into raw text.

    Args:
        file_bytes: Raw file content.
        file_name:  Original filename (used to determine parser).

    Returns:
        Extracted plain text string.

    Raises:
        ValueError: for unsupported file types or empty content.
    """
    ext = _sniff_extension(file_bytes, file_name)
    logger.info(f"[parse_tool] Parsing '{file_name}' (resolved ext={ext})")

    if ext == ".pdf":
        text = _parse_pdf(file_bytes)
    elif ext in (".docx", ".doc"):
        text = _parse_docx(file_bytes)
    else:
        raise ValueError(
            f"Unsupported file type '{ext}' for '{file_name}'. "
            f"Only PDF and DOCX are supported."
        )

    text = text.strip()
    if not text:
        raise ValueError(
            f"Parsed text is empty for '{file_name}'. "
            f"File may be image-based or corrupted."
        )

    logger.info(f"[parse_tool] Extracted {len(text)} characters from '{file_name}'")
    return text
