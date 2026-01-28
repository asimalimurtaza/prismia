# from agents.base_agent import BaseAgentGraph
# from typing import List, Optional
# from pydantic import BaseModel
# from tools.tools import (
#     post_job_on_indeed,
#     shortlist_candidates,
#     schedule_interview,
#     draft_offer_letter,
#     send_assessment,
#     post_job_on_linkedin,
#     screen_resumes,
#     conduct_background_check,
#     send_rejection_email,
#     onboard_new_hire,
#     generate_interview_questions
# )
#
# from tools.hr_agent.db_crud_tools import (
#     fetch_candidate_details,
#     add_candidate_agent,
#     update_candidate,
#     delete_candidate,
#     candidate_exists,
#     count_candidates,
#     search_candidates_by_status,
#     list_candidates,
# )
#
# class ToolIntent(BaseModel):
#     tool_name: str
#     args: dict
#
# class HRIntentOutput(BaseModel):
#     tools: List[ToolIntent]
#     summary_goal: str
#
# class HRAgentGraph(BaseAgentGraph):
#     def __init__(self, llm):
#         tools = [
#             schedule_interview,
#             send_assessment,
#             draft_offer_letter,
#             post_job_on_indeed,
#             shortlist_candidates,
#             post_job_on_linkedin,
#             screen_resumes,
#             conduct_background_check,
#             send_rejection_email,
#             onboard_new_hire,
#             generate_interview_questions,
#             fetch_candidate_details,
#             add_candidate_agent,
#             update_candidate,
#             delete_candidate,
#             candidate_exists,
#             count_candidates,
#             search_candidates_by_status,
#             list_candidates,
#         ]
#         super().__init__(llm, tools)
#
#     def goal_node(self, state):
#         user_input = state["messages"][-1].content
#
#         # Ask LLM to classify the user's intention & required tools
#         intent = self.llm.with_structured_output(HRIntentOutput).invoke([
#             {
#                 "role": "system",
#                 "content": "You are an HR agent that selects tools needed to fulfill user requests."
#             },
#             {
#                 "role": "user",
#                 "content": f"""
#             User request: "{user_input}"
#
#             Available tools:
#             - schedule_interview(candidate_name)
#             - send_assessment(candidate_name, assessment_type)
#             - draft_offer_letter(candidate_name, job_title)
#             - post_job_on_indeed(job_title, location)
#             - shortlist_candidates(job_title)
#             - post_job_on_linkedin(job_title, location)
#             - screen_resumes(job_title)
#             - conduct_background_check(candidate_name)
#             - send_rejection_email(candidate_name)
#             - onboard_new_hire(candidate_name, start_date)
#             - generate_interview_questions(job_title)
#             - fetch_candidate_details(candidate_id)
#             - add_candidate_agent(first_name, last_name, email, phone, status)
#             - update_candidate(email, first_name, last_name, phone, status)
#             - delete_candidate(candidate_email)
#             - candidate_exists(email)
#             - count_candidates()
#             - search_candidates_by_status(status)
#             - list_candidates()
#
#             Return only the tools the user actually wants, and extract args.
#             """
#             }
#         ])
#
#         allowed = [t.tool_name for t in intent.tools]
#
#         # Rebuild agent with selected tools
#         self.rebuild_agent(allowed)
#
#         return {
#             **state,
#             "goal": intent.summary_goal,
#             "allowed_tools": allowed,
#             "intended_calls": [t.dict() for t in intent.tools],
#         }