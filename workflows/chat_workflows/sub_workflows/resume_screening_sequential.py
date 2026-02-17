from typing import TypedDict, Sequence, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from tools.hr_chat.resume_screening_tools import (
    fetch_resumes_from_source,
    parse_embed_resumes,
    rank_score_resumes
)

# TOOLS
tools = [fetch_resumes_from_source, rank_score_resumes, parse_embed_resumes]

# AGENT STATE
class ResumeWorkflowState(TypedDict):
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]
    job_role: str

def fetch_resume_node(state: ResumeWorkflowState):
    print("Invoking fetch_resumes_from_source with job_role:", state["job_role"])
    fetch_resumes_from_source.invoke((state["job_role"]))

def parse_embed_resume_node(state: ResumeWorkflowState):
    parse_embed_resumes.invoke(())

def rank_score_node(state: ResumeWorkflowState):
    rank_score_resumes.invoke(())

# BUILD GRAPH
graph = StateGraph(ResumeWorkflowState)
graph.add_node("fetch_resume", fetch_resume_node)
graph.add_node("parse_embed", parse_embed_resume_node)
graph.add_node("rank_score", rank_score_node)


graph.set_entry_point("fetch_resume")
graph.add_edge("fetch_resume", "parse_embed")
graph.add_edge("parse_embed", "rank_score")


resume_workflow_sequential_app = graph.compile()
