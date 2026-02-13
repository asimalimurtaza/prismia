from fastapi import FastAPI
from pydantic import BaseModel
from workflows.chat_workflows.agent_chat_workflow import agent_app
from workflows.chat_workflows.resume_screening_workflow import resume_workflow_app
from langchain_core.messages import HumanMessage
from routes.hr_chat import router as hr_router
from workflows.interview_scheduling_workflows.interview_scheduling_workflow import interview_scheduling_workflow_app


class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    response: str
app = FastAPI()
app.include_router(hr_router)

# fastAPI endpoint
@app.post("/agent/hr",response_model=ChatResponse)
def run_hr_agent(req: ChatRequest):
    initial_state = {
        "session_id": req.session_id,
        "messages": [HumanMessage(content=req.message)],  # user message
    }

    # Run graph
    final_state = None
    for step in agent_app.stream(initial_state, stream_mode="values"):
        final_state = step

    # Extract the last assistant message
    all_msgs = final_state["messages"]
    last_msg = [m for m in all_msgs if m.type == "ai"][-1]

    return ChatResponse(response=last_msg.content)

@app.post("/agent/hr/resume-screening",response_model=ChatResponse)
def run_hr_resume_screening(req: ChatRequest):
    initial_state = {
        "session_id": req.session_id,
        "messages": [HumanMessage(content=req.message)],  # user message
    }

    # Run graph
    final_state = None
    for step in resume_workflow_app.stream(initial_state, stream_mode="values"):
        final_state = step

    # Extract the last assistant message
    all_msgs = final_state["messages"]
    last_msg = [m for m in all_msgs if m.type == "ai"][-1]

    return ChatResponse(response=last_msg.content)


@app.post("/agent/hr/interview-scheduling",response_model=ChatResponse)
def run_hr_interview_scheduling(req: ChatRequest):
    initial_state = {
        "session_id": req.session_id,
        "messages": [HumanMessage(content=req.message)],  # user message
    }

    # Run graph
    final_state = None
    for step in interview_scheduling_workflow_app.stream(initial_state, stream_mode="values"):
        final_state = step

    # Extract the last assistant message
    all_msgs = final_state["messages"]
    last_msg = [m for m in all_msgs if m.type == "ai"][-1]

    return ChatResponse(response=last_msg.content)