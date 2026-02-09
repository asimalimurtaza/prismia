from PyPDF2 import PdfReader
import re

# This module provides functionality to parse resumes in PDF format and extract relevant information such as experience, education, skills, projects, and certifications.
def parse_resume(file_path: str) -> str:
    """
    Parses a resume file (PDF) and returns the extracted text.
    """
    try:
        # Read the PDF and extract sections like Education, Experience, Skills, Projects etc.
        reader = PdfReader(file_path)

        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"

        #extract Experience section, Education, Skills, Projects etc. using regex or simple string parsing
        structered_text = re.findall(r"(Experience|Education|Skills|Projects|Certifications)(.*?)(?=(Experience|Education|Skills|Projects|Certifications|$))", text, re.DOTALL)
        text = "\n".join([f"{section[0]}:\n{section[1].strip()}" for section in structered_text])
        return text
    except Exception as e:
        raise ValueError(f"Failed to parse resume: {str(e)}")