"""
Prismia Multi-Agent System Interactive CLI Tester (Agents 1 - 6)
Run this script to test multi-step plan execution, email templates, SMS, scorecards, and onboarding checklists!
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from langchain_core.messages import HumanMessage
from app.core.config import settings
from app.core.database.postgres import init_db
from app.agents.supervisor import RecruitmentSupervisor
from app.agents.resume_screening import ResumeScreeningAgent
from app.agents.interview_scheduling import InterviewSchedulingAgent
from app.agents.outreach import OutreachAgent
from app.agents.evaluation import EvaluationAgent
from app.agents.onboarding import OnboardingAgent
from langchain_groq import ChatGroq


def get_llm():
    return ChatGroq(groq_api_key=settings.GROQ_API_KEY, model_name=settings.MODEL)


def main():
    print("=" * 75)
    print("  PRISMIA COMPLETE MULTI-AGENT RECRUITMENT SYSTEM TESTER (AGENTS 1 - 6)")
    print("=" * 75)

    init_db()
    llm = get_llm()
    supervisor = RecruitmentSupervisor(llm).compile()

    print("[OK] System initialized. Type your query below (or 'exit' to quit).\n")

    sample_queries = [
        "1. Render and send HTML email template 'offer_letter' for candidate alice@example.com",
        "2. Send SMS interview reminder to candidate phone +15551234567",
        "3. Generate e-signature offer link for candidate bob@example.com for Python Dev salary $130,000",
        "4. Aggregate multi-interviewer feedback for application app_101",
        "5. Analyze feedback sentiment for notes: 'Candidate was excellent, passed coding challenge with strong scores'",
        "6. Auto advance candidate stage for application app_101 based on average rating",
        "7. Generate onboarding checklist for candidate Carol Danvers for application app_202",
        "8. Track onboarding progress for application app_202",
        "9. Send welcome package email to carol@example.com for start date 2026-09-15"
    ]
    print("Sample queries to try:")
    for sq in sample_queries:
        print(f"  • {sq}")
    print("-" * 75)

    session_counter = 1
    while True:
        try:
            user_input = input("\n[Recruiter Query] > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "q"]:
                print("Exiting test runner. Goodbye!")
                break

            session_id = f"cli_session_{session_counter}"
            session_counter += 1

            print(f"\n[1. Supervisor] Analyzing multi-step execution plan...")
            sup_state = supervisor.invoke({
                "session_id": session_id,
                "messages": [HumanMessage(content=user_input)],
                "agent_history": []
            })

            target = sup_state.get("current_agent", "FINISH")
            plan_steps = sup_state.get("plan_steps", [target])
            approval = sup_state.get("requires_approval", False)

            print(f"[2. Plan Extracted] Target Agent: '{target}' | Steps: {plan_steps} | HITL Approval Required: {approval}")

            if target == "resume_screening":
                agent = ResumeScreeningAgent(llm).compile()
            elif target == "interview_scheduling":
                agent = InterviewSchedulingAgent(llm).compile()
            elif target == "outreach":
                agent = OutreachAgent(llm).compile()
            elif target == "evaluation":
                agent = EvaluationAgent(llm).compile()
            elif target == "onboarding":
                agent = OnboardingAgent(llm).compile()
            else:
                print(f"[Result] Plan: {plan_steps}. Orchestrator ready.")
                continue

            print(f"[3. Executing {target}...] Running state graph & tools...")
            res = agent.invoke({
                "session_id": session_id,
                "messages": [HumanMessage(content=user_input)],
                "allowed_tools": [],
                "executed_tools": [],
                "tool_executed": False,
                "intended_calls": [],
                "agent_ran": False,
                "goal": user_input
            })

            msgs = res.get("messages", [])
            last_msg = msgs[-1].content if msgs else "Task completed."

            print("\n" + "=" * 40 + " AGENT RESULT " + "=" * 40)
            print(last_msg)
            print("=" * 94)

        except KeyboardInterrupt:
            print("\nExiting. Bye!")
            break
        except Exception as e:
            print(f"\n[Error]: {str(e)}")


if __name__ == "__main__":
    main()
