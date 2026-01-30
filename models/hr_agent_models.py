import uuid
from sqlalchemy import (
    Column, String, Integer, Text, Date, DateTime,
    Boolean, DECIMAL, JSON, ForeignKey, func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from databases.postgres import Base
from datetime import datetime


# USERS
class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(150), nullable=False)
    email = Column(String(200), nullable=False, unique=True)
    role = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


# CANDIDATES
class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    first_name = Column(String(150), nullable=False)
    last_name = Column(String(150), nullable=False)
    email = Column(String(200), nullable=False)
    phone = Column(String(50))
    status = Column(String(50), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)

    documents = relationship("CandidateDocument", cascade="all, delete")


# JOBS
class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(200), nullable=False)
    department = Column(String(150))
    description = Column(Text)
    status = Column(String(50), default="open")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


# APPLICATIONS
class Application(Base):
    __tablename__ = "applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"))
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="SET NULL"))
    status = Column(String(50), default="applied")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


# RESUME SCREENINGS
class ResumeScreening(Base):
    __tablename__ = "resume_screenings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"))
    experience_years = Column(DECIMAL(4, 1))
    skill_match_score = Column(DECIMAL(5, 2))
    role_fit_score = Column(DECIMAL(5, 2))
    education_level = Column(String(120))
    email_similarity = Column(DECIMAL(5, 2))
    resume_text = Column(Text)
    parsed_json = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)


# CANDIDATE DOCUMENTS
class CandidateDocument(Base):
    __tablename__ = "candidate_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id = Column(UUID(as_uuid=True), ForeignKey("candidates.id", ondelete="CASCADE"))
    type = Column(String(50))
    file_url = Column(Text, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)


# INTERVIEWS
class Interview(Base):
    __tablename__ = "interviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id = Column(UUID(as_uuid=True), ForeignKey("applications.id", ondelete="CASCADE"))
    interviewer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    scheduled_at = Column(DateTime)
    completed_at = Column(DateTime)
    feedback_notes = Column(Text)
    rating = Column(DECIMAL(5, 2))
    status = Column(String(50), default="scheduled")
    created_at = Column(DateTime, default=datetime.utcnow)


# ONBOARDING RECORDS
class OnboardingRecord(Base):
    __tablename__ = "onboarding_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id = Column(UUID(as_uuid=True), ForeignKey("applications.id", ondelete="CASCADE"), unique=True)
    start_date = Column(Date)
    completion_date = Column(Date)
    status = Column(String(50), default="in_progress")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


# ONBOARDING TASKS
class OnboardingTask(Base):
    __tablename__ = "onboarding_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    onboarding_id = Column(UUID(as_uuid=True), ForeignKey("onboarding_records.id", ondelete="CASCADE"))
    task_name = Column(String(200), nullable=False)
    completed = Column(Boolean, default=False)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)


# HIRING METRICS
class HiringMetric(Base):
    __tablename__ = "hiring_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metric_name = Column(String(120), nullable=False)
    metric_value = Column(DECIMAL(12, 4))
    snapshot_date = Column(Date, default=datetime.utcnow)


# CHAT SESSIONS
class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime)


# AGENT ACTIONS
class AgentAction(Base):
    __tablename__ = "agent_actions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"))
    action_name = Column(String(200))
    action_payload = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)


# ACTIVITY LOGS
class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_type = Column(String(80))
    entity_id = Column(UUID(as_uuid=True))
    event = Column(String(200))
    details = Column(JSONB)
    created_at = Column(DateTime, default=datetime.utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(Text, nullable=False, index=True)
    role = Column(Text, nullable=False)  # system | user | assistant
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    
