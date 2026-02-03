# internal/storage_local.py
import os

LOCAL_RESUME_DIR = "resumes"

def save_to_local(filename: str, data: bytes) -> str:
    """Save file to ./resumes directory."""
    os.makedirs(LOCAL_RESUME_DIR, exist_ok=True)

    file_path = os.path.join(LOCAL_RESUME_DIR, filename)

    with open(file_path, "wb") as f:
        f.write(data)

    return file_path
