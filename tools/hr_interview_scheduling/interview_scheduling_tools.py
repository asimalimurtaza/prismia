from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from typing import List
@tool
def fetch_candidates_status() -> List:
    """
    Fetch the status of all candidates
    Args:
        None
    Returns:
         A list of all candidates
    """
    candidates_status = []