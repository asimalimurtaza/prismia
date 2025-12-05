# from fastapi import FastAPI
# from pydantic import BaseModel
# from agents.agent import agent  # Import your agent function

# app = FastAPI()

# class AgentQuery(BaseModel):
#     query: str

# @app.post("/agent")
# async def agent_route(request: AgentQuery):
#     response = agent(request.query)
#     # Convert non-serializable objects to plain text
#     safe_response = str(response)

#     print(f"Agent response: {safe_response}")
#     return {"response": safe_response}



# from fastapi import FastAPI
# from fastapi.responses import StreamingResponse
# from pydantic import BaseModel
# from agent_templates.hr_agent import HRAgentGraph
# from langchain_groq import ChatGroq
# from langchain_core.messages import HumanMessage
# import os
# import asyncio
# import dotenv
# import json
# import time

# dotenv.load_dotenv()
# MODEL = "llama-3.3-70b-versatile"
# groq_api_key = os.getenv("GROQ_API_KEY")
# if not groq_api_key:
#     raise ValueError("GROQ_API_KEY is not set.")

# app = FastAPI()

# llm = ChatGroq(
#     model=MODEL,
#     temperature=0.1,
#     max_tokens=None,
#     timeout=None,
#     max_retries=2,
# )

# hr_agent_graph = HRAgentGraph(llm).compile()

# class AgentQuery(BaseModel):
#     query: str

# def serialize_message(msg):
#     """Convert LangChain message objects into plain dicts."""
#     if isinstance(msg, dict):
#         return {k: serialize_message(v) for k, v in msg.items()}
#     elif isinstance(msg, list):
#         return [serialize_message(v) for v in msg]
#     elif hasattr(msg, "content") and hasattr(msg, "type"):
#         return {
#             "type": getattr(msg, "type", "unknown"),
#             "role": getattr(msg, "role", None),
#             "content": str(getattr(msg, "content", "")),
#         }
#     elif hasattr(msg, "content"):
#         return {"content": str(msg.content)}
#     else:
#         return str(msg)

# @app.post("/agent/hr/stream")
# async def run_hr_agent_stream(request: AgentQuery):
#     state = {
#         "messages": [HumanMessage(content=request.query)],
#         "allowed_tools": [
#             "post_job_on_indeed",
#             "shortlist_candidates",
#             "schedule_interview",
#             "draft_offer_letter",
#         ],
#         "goal": None,
#         "tool_executed": False,
#     }

#     # Generator function for streaming
#     async def event_stream():
#         try:
#             # stream() yields intermediate chunks as they are produced
#             for chunk in hr_agent_graph.stream(state):
#                 # Each chunk is a dict representing new messages or tool actions
#                 yield f"data: {json.dumps(serialize_message(chunk))}\n\n"
#                 await asyncio.sleep(0.01)  # tiny pause to flush
#             # signal completion
#             yield "data: [DONE]\n\n"
#         except Exception as e:
#             yield f"data: {json.dumps({'error': str(e)})}\n\n"

#     return StreamingResponse(event_stream(), media_type="text/event-stream")

from fastapi import FastAPI
from pydantic import BaseModel
from agent_templates.hr_agent import HRAgentGraph
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
import os
import dotenv

# request schema


class AgentQuery(BaseModel):
    query: str


# get the env var
dotenv.load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY is not set.")

# model nameeeee
MODEL = "llama-3.3-70b-versatile"

app = FastAPI()

# creating llm for agent
llm = ChatGroq(
    model=MODEL,
    temperature=0.1,
    max_tokens=None,
    timeout=None,
    max_retries=1,
    # other params...
)

# initialising hr agent once with the llm
hr_agent_graph = HRAgentGraph(llm).compile()


# fastAPI endpoint
@app.post("/agent/hr")
async def run_hr_agent(request: AgentQuery):
    # for converting user msg into LangChain compatible format
    def convert_to_lc(msg):
        role = msg["role"]
        content = msg["content"]

        if role == "user":
            return HumanMessage(content=content)
        elif role == "assistant":
            return AIMessage(content=content)
        elif role == "system":
            return SystemMessage(content=content)
        else:
            raise ValueError(f"Unknown role: {role}")

    # Build initial agent state
    state = {
        "messages": [
            HumanMessage(content=request.query)
        ],
        "allowed_tools": [
            "post_job_on_indeed",
            "shortlist_candidates",
            "schedule_interview",
            "draft_offer_letter",
            "send_assessment",
        ],
        "goal": None,
        "tool_executed": False
    }

    # run the agent graph
    result = hr_agent_graph.invoke(state)

    # extract the final AI message
    final_msg = result["messages"][-1].content

    return {
        "response": final_msg,
        "full_state": result  # optional: send everything if you want
    }