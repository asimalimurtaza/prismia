"""
DateTime parsing utilities for interview scheduling.
"""
from dateparser import parse
from datetime import datetime


def parse_datetime(datetime_str: str) -> datetime:
    """
    Parse natural language datetime string into a datetime object.

    Args:
        datetime_str (str): Natural language datetime string (e.g., "tomorrow 3pm", "next week").

    Returns:
        datetime: Parsed datetime object.

    Raises:
        ValueError: If datetime string cannot be parsed.
    """
    dt = parse(datetime_str)
    if not dt:
        raise ValueError(f"Unable to parse scheduled time '{datetime_str}'. Please provide a valid datetime.")
    return dt

