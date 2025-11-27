# from fastapi import FastAPI
# from pydantic import BaseModel, Field
# from typing import List, Dict, Any, Union

# from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
# from agents.agent_graph import hr_agent_graph  # <-- Correct Graph Import

# app = FastAPI()

# # --- Custom Pydantic Message Model ---
# class CustomBaseMessage(BaseModel):
#     type: str = Field(..., description="Message type: 'human', 'ai', 'tool'")
#     content: Union[str, List[Dict[str, Any]]] = Field(..., description="Content of the message")
#     name: Union[str, None] = Field(None, description="Tool name if message type is 'tool'")

#     def to_lc_message(self) -> BaseMessage:
#         if self.type == "human":
#             return HumanMessage(content=self.content)
#         elif self.type == "ai":
#             return AIMessage(content=self.content)
#         elif self.type == "tool" and self.name:
#             return ToolMessage(content=self.content, name=self.name)
#         else:
#             raise ValueError(f"Unknown message type or missing tool name: {self.type}")

#     @classmethod
#     def from_lc_message(cls, lc_message: BaseMessage):
#         if isinstance(lc_message, HumanMessage):
#             return cls(type="human", content=lc_message.content)
#         elif isinstance(lc_message, AIMessage):
#             return cls(type="ai", content=lc_message.content)
#         elif isinstance(lc_message, ToolMessage):
#             return cls(type="tool", content=lc_message.content, name=lc_message.name)
#         else:
#             return cls(type="unknown", content=str(lc_message))

# # --- Request Body Model ---
# class AgentQuery(BaseModel):
#     query: str
#     history: List[CustomBaseMessage] = []

# # --- Allowed Tools Extractor ---
# def get_allowed_tools(user_input: str) -> List[str]:
#     allowed = []
#     if "post job" in user_input.lower():
#         allowed.append("post_job_on_indeed")
#     if "schedule interview" in user_input.lower():
#         allowed.append("schedule_interview")
#     if "shortlist" in user_input.lower():
#         allowed.append("shortlist_candidates")
#     return allowed

# # --- Main Agent Endpoint ---
# @app.post("/agent")
# async def agent_endpoint(request_data: AgentQuery):
#     user_input = request_data.query.strip()
#     allowed_tools = get_allowed_tools(user_input)

#     # Convert history to LangChain messages
#     conversation_history_lc = [msg.to_lc_message() for msg in request_data.history]
#     # Add current user input
#     conversation_history_lc.append(HumanMessage(content=user_input))

#     # Initial state for LangGraph
#     agent_state = {
#         "messages": conversation_history_lc,
#         "allowed_tools": allowed_tools,
#         "tools_done": False
#     }

#     try:
#         final_messages = []

#         # Stream steps from hr_agent_graph (Tool interception & Summarizer handled in Graph)
#         for step in hr_agent_graph.stream(agent_state):
#             if "messages" in step:
#                 final_messages = step["messages"]

#         # Prepare response for frontend
#         response_messages = [CustomBaseMessage.from_lc_message(m) for m in final_messages]

#         return {
#             "response": response_messages[-1].content if response_messages else "No response generated.",
#             "history": response_messages
#         }

#     except Exception as e:
#         print(f"Error processing agent request: {e}")
#         error_history_for_frontend = [CustomBaseMessage.from_lc_message(msg) for msg in conversation_history_lc]
#         return {
#             "response": f"An error occurred: {str(e)}",
#             "history": error_history_for_frontend
#         }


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


from fastapi import FastAPI
from pydantic import BaseModel
from agent_templates.hr_agent import HRAgentGraph
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
import os
import dotenv

#request schema
class AgentQuery(BaseModel):
    query: str

# get the env var
dotenv.load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY is not set.")

#model nameeeee
MODEL = "llama-3.3-70b-versatile"

app = FastAPI()

#creating llm for agent
llm = ChatGroq(
    model=MODEL,
    temperature=0.1,
    max_tokens=None,
    timeout=None,
    max_retries=2,
    # other params...
)

#initialising hr agent once with the llm
hr_agent_graph = HRAgentGraph(llm).compile()


# fastAPI endpoint
@app.post("/agent/hr")
async def run_hr_agent(request: AgentQuery):
    #for converting user msg into LangChain compatible format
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
