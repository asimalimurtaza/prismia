import json
from groq import Groq
from tools.tools import post_job_on_indeed, schedule_interview, shortlist_candidates
import os
import dotenv
from tools.tools import post_job_on_indeed, schedule_interview, shortlist_candidates, post_job_on_linkedin, screen_resumes, draft_offer_letter, send_assessment

available_functions = {
    "post_job_on_indeed": post_job_on_indeed,
    "schedule_interview": schedule_interview,
    "shortlist_candidates": shortlist_candidates,
    "post_job_on_linkedin": post_job_on_linkedin,
    "screen_resumes": screen_resumes,
    "draft_offer_letter": draft_offer_letter,
    "send_assessment": send_assessment
}


dotenv.load_dotenv()
groq_api_key = os.getenv("GROQ_API_KEY")
if not groq_api_key:
    raise ValueError("GROQ_API_KEY is not set.")

client = Groq(api_key=groq_api_key)
MODEL = "llama-3.3-70b-versatile"

tools = [
    {
        "type": "function",
        "function": {
            "name": "post_job_on_indeed",
            "description": "Post a job on Indeed platform.",
            "parameters": {
                "type": "object",
                "properties": {
                    "job_title": {"type": "string", "description": "Job title to post."},
                    "location": {"type": "string", "description": "Job location."}
                },
                "required": ["job_title", "location"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "schedule_interview",
            "description": "Schedule an interview with a candidate.",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_name": {"type": "string", "description": "Name of candidate."}
                },
                "required": ["candidate_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "shortlist_candidates",
            "description": "Shortlist candidates for a job title.",
            "parameters": {
                "type": "object",
                "properties": {
                    "job_title": {"type": "string", "description": "Job title to shortlist for."}
                },
                "required": ["job_title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "post_job_on_linkedin",
            "description": "Post a job on LinkedIn platform.",
            "parameters": {
                "type": "object",
                "properties": {
                    "job_title": {"type": "string", "description": "Job title to post."},
                    "location": {"type": "string", "description": "Job location."}
                },
                "required": ["job_title", "location"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "screen_resumes",
            "description": "Screen resumes against job criteria.",
            "parameters": {
                "type": "object",
                "properties": {
                    "resume_data": {"type": "string", "description": "Resume data to screen."},
                    "job_criteria": {"type": "string", "description": "Criteria for screening resumes."}
                },
                "required": ["resume_data", "job_criteria"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "draft_offer_letter",
            "description": "Draft an offer letter for a candidate.",
            "parameters": {
                "type": "object",
                "properties": {
                    "candidate_name": {"type": "string", "description": "Name of candidate."},
                    "job_title": {"type": "string", "description": "Job title offered."},
                    "salary": {"type": "string", "description": 'Salary offered.'}
                },
                'required': ['candidate_name', 'job_title', 'salary']
            }
        }
    },
    {
        'type': 'function',
        'function': {
            'name': 'send_assessment',
            'description': 'Send an assessment to a candidate.',
            'parameters': {
                'type': 'object',
                'properties': {
                    'candidate_name': {'type': 'string', 'description': 'Name of the candidate.'},
                    'assessment_type': {'type': 'string', 'description': 'Type of assessment to send.'}
                },
                'required': ['candidate_name', 'assessment_type']
            }
        }
    }
]


def agent(user_query: str):
    # Initial Messages
    messages = [
        {"role": "system", "content": "You are an HR assistant. Use tools to execute tasks if needed."},
        {"role": "user", "content": user_query}
    ]

    # First API Call - Let Groq decide tool calls
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice="auto"
    )

    response_message = response.choices[0].message
    tool_calls = response_message.tool_calls

    if tool_calls:
        # Add LLM's tool_call message into the conversation
        messages.append(response_message)

        # Execute the tool calls
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_to_call = available_functions[function_name]
            function_args = json.loads(tool_call.function.arguments)

            # Execute Tool
            tool_result = function_to_call.invoke(input=function_args)

            # Append Tool Result Back to Messages
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": tool_result
            })

        # Final Response after tool execution
        final_response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
        return final_response.choices[0].message.content
    else:
        # No tool was called, return direct LLM response
        return response_message.content