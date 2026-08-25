import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Text, Date, DateTime,
    Boolean, DECIMAL, JSON, ForeignKey, func
)
from sqlalchemy.orm import relationship
from app.core.database.postgres import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(150), nullable=False)
    email = Column(String(200), nullable=False, unique=True)
    role = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    first_name = Column(String(150), nullable=False)
    last_name = Column(String(150), nullable=False)
    email = Column(String(200), nullable=False)
    phone = Column(String(50))
    status = Column(String(50), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)

    documents = relationship("CandidateDocument", cascade="all, delete")


class Job(Base):
    __tablename__ = "jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    title = Column(String(200), nullable=False)
    department = Column(String(150))
    description = Column(Text)
    status = Column(String(50), default="open")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class Application(Base):
    __tablename__ = "applications"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    candidate_id = Column(String(36), ForeignKey("candidates.id", ondelete="CASCADE"))
    job_id = Column(String(36), ForeignKey("jobs.id", ondelete="SET NULL"))
    status = Column(String(50), default="applied")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class CandidateDocument(Base):
    __tablename__ = "candidate_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    candidate_id = Column(String(36), ForeignKey("candidates.id", ondelete="CASCADE"))
    type = Column(String(50))
    file_url = Column(Text, nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id", ondelete="CASCADE"))
    interviewer_id = Column(String(36), ForeignKey("users.id"))
    scheduled_at = Column(DateTime)
    completed_at = Column(DateTime)
    feedback_notes = Column(Text)
    rating = Column(DECIMAL(5, 2))
    status = Column(String(50), default="scheduled")
    created_at = Column(DateTime, default=datetime.utcnow)


class OnboardingRecord(Base):
    __tablename__ = "onboarding_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("applications.id", ondelete="CASCADE"), unique=True)
    start_date = Column(Date)
    completion_date = Column(Date)
    status = Column(String(50), default="in_progress")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
