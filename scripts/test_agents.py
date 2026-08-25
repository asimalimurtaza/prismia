"""
Prismia Multi-Agent System Interactive CLI Tester
Run this script to test agent routing and tool execution directly from your terminal!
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
from langchain_groq import ChatGroq


def get_llm():
    return ChatGroq(groq_api_key=settings.GROQ_API_KEY, model_name=settings.MODEL)


def main():
    print("=" * 60)
    print("  PRISMIA MULTI-AGENT RECRUITMENT SYSTEM TESTER")
    print("=" * 60)
    
    # Initialize DB tables
    init_db()
    llm = get_llm()
    supervisor = RecruitmentSupervisor(llm).compile()
    
    print("[OK] System initialized. Type your query below (or 'exit' to quit).\n")
    
    sample_queries = [
        "1. Screen candidate resumes for Senior Python Engineer role",
        "2. Check available interview slots for tomorrow",
        "3. Draft an offer letter for Alice Johnson as Python Engineer with salary $120,000",
        "4. Submit interview feedback for interview ID 123 with rating 4.5"
    ]
    print("Sample queries to try:")
    for sq in sample_queries:
        print(f"  • {sq}")
    print("-" * 60)
    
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
            
            print(f"\n[1. Supervisor] Analyzing intent...")
            sup_state = supervisor.invoke({
                "session_id": session_id,
                "messages": [HumanMessage(content=user_input)],
                "agent_history": []
            })
            
            target = sup_state.get("current_agent", "FINISH")
            print(f"[2. Router Decision] Target Agent -> '{target}'")
            
            if target == "resume_screening":
                agent = ResumeScreeningAgent(llm).compile()
            elif target == "interview_scheduling":
                agent = InterviewSchedulingAgent(llm).compile()
            elif target == "outreach":
                agent = OutreachAgent(llm).compile()
            elif target == "evaluation":
                agent = EvaluationAgent(llm).compile()
            else:
                print(f"[Result] Response: Received query. Orchestrator ready.")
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
