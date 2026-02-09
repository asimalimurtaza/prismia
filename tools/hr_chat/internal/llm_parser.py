from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

#function to convert resume text into structured JSON using LLM
def convert_to_json_llm(query: str) -> str:
    prompt = f"""
    Given the resume text, convert the resume text into structured json for easy parsing. Focus on extracting key information such as skills, experience, education, and projects. The JSON should be in the following format:
{{
    "education": [
        {{
            "degree": "degree will be here",
            "institution": "University of Example",
            "year": year or expected graduation year,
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

    model = ChatGroq(model="llama-3.1-8b-instant",
                     temperature=1,
                     )
    response = model.invoke([HumanMessage(content=prompt)])
    return response.content