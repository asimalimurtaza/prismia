import csv
import io
from typing import List, Dict


def parse_candidates_csv(file_bytes: bytes) -> List[Dict]:
    """
    Parses CSV file containing candidates and validates required header columns.
    """
    try:
        decoded = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        decoded = file_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(decoded))
    required = {"first_name", "last_name", "email", "phone", "status"}
    headers = set(reader.fieldnames or [])

    if not required.issubset(headers):
        missing = required - headers
        raise ValueError(f"Missing required fields: {missing}")

    candidates = []
    for row in reader:
        item = {k.strip(): v.strip() for k, v in row.items() if k and v}
        if item:
            candidates.append(item)

    return candidates
