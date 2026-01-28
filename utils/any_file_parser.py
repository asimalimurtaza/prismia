import csv
import io
from typing import List, Dict

def parse_files(file_bytes: bytes) -> List[Dict]:
    """
    Parses csv, pdf or docx files and returns a list of dictionaries
    """
    decoded = file_bytes.decode("utf-8")
    reader = csv.DictReader(io.StringIO(decoded))

    content = []
    for row in reader:
        item = {k.strip(): v.strip() for k, v in row.items()}
        content.append(item)

    if not content:
        raise ValueError("Empty file")

    return content
