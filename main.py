from fastapi import FastAPI
from pydantic import BaseModel
from agent_templates.hr_agent import HRAgentGraph
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
import os
import dotenv
from routes.hr import router as hr_router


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
app.include_router(hr_router)

# creating llm for agent
llm = ChatGroq(
    model=MODEL,
    temperature=0.1,
    max_tokens=None,
    timeout=None,
    max_retries=1,
)

# initialising hr agent once with the llm
hr_agent = HRAgentGraph(llm)
hr_agent_graph = hr_agent.compile()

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
        "allowed_tools": [],
        "goal": None,
        "tool_executed": False,
        "intended_calls": [],
        "workflow": None
    }
    
    # run the agent graph
    result = hr_agent_graph.invoke(state)

    def combine_tool_and_ai_messages(messages):
        output_lines = []
        for m in messages:
            # check message type via attribute
            if hasattr(m, "type") and m.type in ("ai", "tool"):
                content = getattr(m, "content", "")
                if content:
                    output_lines.append(content)
        return "\n".join(output_lines)

    combined_content = combine_tool_and_ai_messages(result["messages"])

    return {
        "response": combined_content,  # full merged content
        "full_state": result
    }
