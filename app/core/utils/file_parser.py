import csv
import io
from typing import List, Dict
import pypdf
import docx


def parse_files(file_bytes: bytes, filename: str = "") -> List[Dict]:
    """
    Parses CSV, PDF, or DOCX file bytes into standard dictionary representations.
    """
    if not file_bytes:
        raise ValueError("Empty file bytes provided")

    filename_lower = filename.lower()

    # 1. PDF File Parsing
    if filename_lower.endswith(".pdf") or file_bytes.startswith(b"%PDF"):
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        extracted_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                extracted_text.append(text.strip())

        full_text = "\n".join(extracted_text)
        if not full_text:
            raise ValueError("Could not extract readable text from PDF")

        return [{"filename": filename, "type": "pdf", "text": full_text, "page_count": len(reader.pages)}]

    # 2. DOCX File Parsing
    elif filename_lower.endswith(".docx") or file_bytes.startswith(b"PK"):
        doc = docx.Document(io.BytesIO(file_bytes))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        full_text = "\n".join(paragraphs)

        if not full_text:
            raise ValueError("Could not extract text from DOCX document")

        return [{"filename": filename, "type": "docx", "text": full_text}]

    # 3. CSV File Parsing
    else:
        try:
            decoded = file_bytes.decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(decoded))
            content = []
            for row in reader:
                item = {k.strip(): v.strip() for k, v in row.items() if k and v}
                if item:
                    content.append(item)

            if not content:
                lines = [line.strip() for line in decoded.splitlines() if line.strip()]
                return [{"filename": filename, "type": "csv_text", "lines": lines}]

            return content
        except Exception as e:
            raise ValueError(f"Failed to parse CSV file: {str(e)}")
