from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    SystemMessage,
)
from databases.postgres import get_db
from models.hr_agent_models import ChatMessage


def load_chat_context(
    session_id: str,
    limit: int = 20,
):
    db = next(get_db())

    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
        .all()
    )

    # Reverse so oldest → newest
    rows = list(reversed(rows))

    messages = []

    for row in rows:
        if row.role == "user":
            messages.append(HumanMessage(content=row.content))
        elif row.role == "assistant":
            messages.append(AIMessage(content=row.content))
        elif row.role == "system":
            messages.append(SystemMessage(content=row.content))

    return messages
