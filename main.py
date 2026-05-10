from fastapi import FastAPI
from pydantic import BaseModel
from workflows.chat_workflows.agent_chat_workflow import agent_app
from workflows.chat_workflows.sub_workflows.resume_screening_workflow import resume_workflow_app
from workflows.interview_scheduling_workflows.interview_scheduling_workflow import interview_workflow_app
from langchain_core.messages import HumanMessage
from routes.hr_chat import router as hr_router
from tools.hr_interview_scheduling.internal.main_helpers import (
    extract_last_ai_message,
    try_resolve_interviewer_and_annotate
)

# ── Resume Screening Module ──────────────────
from routes.resume_screening.jobs import router as jobs_router
from routes.resume_screening.screenings import router as screenings_router
# ────────────────────────────────────────────
# ── Interview Module ──────────────────
from routes.interviews import router as interviews_router

class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    response: str


app = FastAPI()

# ── CORS ─────────────────────────────────────
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ─────────────────────────────────────────────

app.include_router(hr_router)

# Resume Screening routes
app.include_router(jobs_router)
app.include_router(screenings_router)

# Interview routes
app.include_router(interviews_router)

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


@app.post("/agent/hr/interview-scheduling", response_model=ChatResponse)
def run_hr_interview_scheduling(req: ChatRequest):
    try:
        initial_state = {
            "session_id": req.session_id,
            "messages": [HumanMessage(content=req.message)],
        }

        final_state = None
        for step in interview_workflow_app.stream(initial_state, stream_mode="values"):
            final_state = step

        response_text = extract_last_ai_message(final_state)

        # Annotate with resolved interviewer id if possible
        #response_text = try_resolve_interviewer_and_annotate(response_text)

        return ChatResponse(response=response_text)

    except Exception as e:
        return ChatResponse(response=f"Interview workflow error: {str(e)}")