# internal/events.py
def publish_resume_event(record: dict):
    print(f"[EVENT] Resume ingested: {record['file_name']}")
