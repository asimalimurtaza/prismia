from tools.hr_chat.resume_screening_tools import parse_embed_resumes, fetch_resumes_from_source, rank_score_resumes
from utils.resume_builder import build_resume_graph_from_yaml

agent_tools = [
    fetch_resumes_from_source,parse_embed_resumes, rank_score_resumes
]

app = build_resume_graph_from_yaml("resume.yaml", agent_tools)

result = app.invoke({
    "session_id": "123",
    "messages": [],
    "job_role": "Software Engineer",
    "outputs": {}
})

print(result["outputs"])