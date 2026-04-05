from PyPDF2 import PdfReader
import re
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
import os

MINI_MODEL = os.getenv("MINI_MODEL")
if not MINI_MODEL:
    raise ValueError("MINI_MODEL is not set.")

model = ChatGroq(model=MINI_MODEL,
                     temperature=1,
                     )

# This module provides functionality to parse resumes in PDF format and extract relevant information such as experience, education, skills, projects, and certifications.
def parser_resume_re(file_path: str) -> str:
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


#function to convert resume text into structured JSON using LLM
def parser_resume_llm(query: str) -> str:
    prompt = f"""
    Given the resume text, convert the resume text into structured json for easy parsing. Focus on extracting key information such as skills, experience, education, and projects. The JSON should be in the following format:
{{
    "education": [
        {{
            "degree": "degree will be here",
            "institution": "University of Example",
            "year": year of graduation/expected graduation, 
        }}
    ],
    "experience": [
        {{
            "job_title": "role will be here",
            "company": "Tech Company",
            "description": "description of work done. merge in a single string if multiple bullet points",
        }}
    ],
    "skills": [skills will be here as a list of strings],
    "projects": [
        {{
            "name": "Personal Portfolio Website",
            "description": "description of project will be here"
        }}
    ],
    "summary": "summary of resume will be here. Include key skills"
}}
    Only return the JSON without any additional text or explanations. Keep the descriptions concise and focused on the most relevant information.
    Resume Text: {query}
    """

    response = model.invoke([HumanMessage(content=prompt)])

    return response.content