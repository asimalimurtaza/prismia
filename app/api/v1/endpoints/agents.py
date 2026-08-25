import json
import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq

from app.core.config import settings
from app.models.schemas import ChatRequest, ChatResponse
from app.agents.supervisor import RecruitmentSupervisor
from app.agents.resume_screening import ResumeScreeningAgent
from app.agents.interview_scheduling import InterviewSchedulingAgent
from app.agents.outreach import OutreachAgent
from app.agents.evaluation import EvaluationAgent
from app.agents.onboarding import OnboardingAgent

router = APIRouter(prefix="/agents", tags=["AI Agents Orchestration"])


def get_llm():
    return ChatGroq(groq_api_key=settings.GROQ_API_KEY, model_name=settings.MODEL)


@router.post("/orchestrate", response_model=ChatResponse)
async def orchestrate_agent(req: ChatRequest):
    """
    Master Multi-Agent Orchestrator endpoint:
    Routes incoming recruiter queries across all 6 specialized recruitment agents.
    """
    try:
        llm = get_llm()
        supervisor = RecruitmentSupervisor(llm)
        compiled_supervisor = supervisor.compile()

        sup_state = compiled_supervisor.invoke({
            "session_id": req.session_id,
            "messages": [HumanMessage(content=req.message)],
            "agent_history": []
        })

        target_agent_name = sup_state.get("current_agent", "FINISH")
        plan_steps = sup_state.get("plan_steps", [target_agent_name])
        requires_approval = sup_state.get("requires_approval", False)

        if target_agent_name == "resume_screening":
            agent = ResumeScreeningAgent(llm).compile()
        elif target_agent_name == "interview_scheduling":
            agent = InterviewSchedulingAgent(llm).compile()
        elif target_agent_name == "outreach":
            agent = OutreachAgent(llm).compile()
        elif target_agent_name == "evaluation":
            agent = EvaluationAgent(llm).compile()
        elif target_agent_name == "onboarding":
            agent = OnboardingAgent(llm).compile()
        else:
            return ChatResponse(
                session_id=req.session_id,
                target_agent="supervisor",
                response=f"Request received: '{req.message}'. Orchestrator plan: {plan_steps}",
                plan_steps=plan_steps,
                requires_approval=requires_approval
            )

        agent_state = agent.invoke({
            "session_id": req.session_id,
            "messages": [HumanMessage(content=req.message)],
            "allowed_tools": [],
            "executed_tools": [],
            "tool_executed": False,
            "intended_calls": [],
            "agent_ran": False,
            "goal": req.message
        })

        msgs = agent_state.get("messages", [])
        last_msg = msgs[-1].content if msgs else "Task completed."

        return ChatResponse(
            session_id=req.session_id,
            target_agent=target_agent_name,
            response=str(last_msg),
            plan_steps=plan_steps,
            requires_approval=requires_approval
        )

    except Exception as e:
        return ChatResponse(
            session_id=req.session_id,
            target_agent="orchestrator",
            response=f"Orchestration error: {str(e)}",
            status="error"
        )


@router.post("/stream")
async def stream_agent(req: ChatRequest):
    """
    Server-Sent Events (SSE) streaming endpoint for live agent reasoning output.
    """
    async def event_generator():
        yield f"data: {json.dumps({'event': 'start', 'session_id': req.session_id})}\n\n"
        await asyncio.sleep(0.1)

        yield f"data: {json.dumps({'event': 'routing', 'status': 'Supervisor analyzing multi-step plan...'})}\n\n"
        await asyncio.sleep(0.2)

        try:
            llm = get_llm()
            agent = ResumeScreeningAgent(llm).compile()
            res = agent.invoke({
                "session_id": req.session_id,
                "messages": [HumanMessage(content=req.message)],
                "allowed_tools": [],
                "executed_tools": [],
                "tool_executed": False,
                "intended_calls": [],
                "agent_ran": False,
                "goal": req.message
            })

            msgs = res.get("messages", [])
            final_text = msgs[-1].content if msgs else "Done."

            yield f"data: {json.dumps({'event': 'chunk', 'content': str(final_text)})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'message': str(e)})}\n\n"

        yield f"data: {json.dumps({'event': 'end'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
