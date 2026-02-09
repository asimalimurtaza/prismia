import json
import re

class ResumeValidationError(Exception):
    pass

def clean_json_string(raw_json: str) -> str:
    cleaned = re.sub(r"```(?:json)?", "", raw_json, flags=re.IGNORECASE).strip()
    return cleaned

def validate_resume_json(raw_json: str) -> dict:
    raw_json = clean_json_string(raw_json)
    # Parse raw JSON into Python dict
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError:
        raise ResumeValidationError("Returned value is not valid JSON.")

    # Required top-level fields
    required_top = ["education", "experience", "skills", "projects", "summary"]
    for key in required_top:
        if key not in data:
            raise ResumeValidationError(f"Missing required field: '{key}'")

    # Validate education
    if not isinstance(data["education"], list):
        raise ResumeValidationError("Field 'education' must be a list.")

    for entry in data["education"]:
        if not isinstance(entry, dict):
            raise ResumeValidationError("Each education entry must be an object.")
        if "degree" not in entry or "institution" not in entry or "year" not in entry:
            raise ResumeValidationError("Education entries must include degree, institution, and year.")
        if not isinstance(entry["degree"], str):
            raise ResumeValidationError("Education 'degree' must be a string.")
        if not isinstance(entry["institution"], str):
            raise ResumeValidationError("Education 'institution' must be a string.")
        if not isinstance(entry["year"], str):
            raise ResumeValidationError("Education 'year' must be an integer.")

    # Validate experience
    if not isinstance(data["experience"], list):
        raise ResumeValidationError("Field 'experience' must be a list.")

    for entry in data["experience"]:
        if not isinstance(entry, dict):
            raise ResumeValidationError("Each experience entry must be an object.")
        required_exp = ["job_title", "company", "description"]
        for key in required_exp:
            if key not in entry:
                raise ResumeValidationError(f"Experience entries must include '{key}'.")
            if not isinstance(entry[key], str):
                raise ResumeValidationError(f"Experience '{key}' must be a string.")

    # Validate skills
    if not isinstance(data["skills"], list):
        raise ResumeValidationError("Field 'skills' must be a list.")
    if not all(isinstance(skill, str) for skill in data["skills"]):
        raise ResumeValidationError("All skills must be strings.")

    # Validate projects
    if not isinstance(data["projects"], list):
        raise ResumeValidationError("Field 'projects' must be a list.")

    for entry in data["projects"]:
        if not isinstance(entry, dict):
            raise ResumeValidationError("Each project entry must be an object.")
        if "name" not in entry or "description" not in entry:
            raise ResumeValidationError("Project entries must include name and description.")
        if not isinstance(entry["name"], str):
            raise ResumeValidationError("Project 'name' must be a string.")
        if not isinstance(entry["description"], str):
            raise ResumeValidationError("Project 'description' must be a string.")

    # Validate summary
    if not isinstance(data["summary"], str):
        raise ResumeValidationError("Field 'summary' must be a string.")

    return data
