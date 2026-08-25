from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict, Any


class ChatRequest(BaseModel):
    session_id: str = Field(..., example="session_101")
    message: str = Field(..., example="Screen candidates for Python developer role")


class ChatResponse(BaseModel):
    session_id: str
    target_agent: str
    response: str
    plan_steps: Optional[List[str]] = None
    requires_approval: bool = False
    status: str = "success"


class CandidateCreate(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    status: str = "active"


class CandidateResponse(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    status: str


class JobCreate(BaseModel):
    title: str
    department: Optional[str] = None
    description: str


class JobResponse(BaseModel):
    id: str
    title: str
    department: Optional[str] = None
    description: str
    status: str
