import csv
import io
from typing import List, Dict

REQUIRED_FIELDS = {"first_name", "last_name", "phone", "email", "status"}  # match your CSV headers

def parse_candidates_csv(file_bytes: bytes) -> List[Dict]:
    """
    Parses CSV into list of candidate dicts and renames fields to match add_candidate tool.
    """
    decoded = file_bytes.decode("utf-8")
    reader = csv.DictReader(io.StringIO(decoded))

    candidates = []
    for row in reader:
        candidate = {k.strip(): v.strip() for k, v in row.items()}

        missing = REQUIRED_FIELDS - candidate.keys()
        if missing:
            raise ValueError(f"Missing required fields: {missing}")

        # Map CSV fields to tool fields
        mapped = {
            "first_name": candidate["first_name"],
            "last_name": candidate["last_name"],
            "phone": candidate["phone"],
            "email": candidate.get("email", "no-email@example.com"),  # fill if missing
            "status": candidate.get("status", "unknown")  # fill if missing
        }

        candidates.append(mapped)

    if not candidates:
        raise ValueError("CSV contains no candidates")

    return candidates
