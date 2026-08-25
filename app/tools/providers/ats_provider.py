from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from app.core.database.postgres import SessionLocal
from app.models.db_models import Candidate, Job


class BaseATSProvider(ABC):
    @abstractmethod
    def list_candidates(self) -> List[Dict]:
        pass

    @abstractmethod
    def get_candidate_by_email(self, email: str) -> Optional[Dict]:
        pass

    @abstractmethod
    def list_open_jobs(self) -> List[Dict]:
        pass


class NativeDatabaseATSProvider(BaseATSProvider):
    def list_candidates(self) -> List[Dict]:
        db = SessionLocal()
        try:
            cands = db.query(Candidate).all()
            return [
                {
                    "id": str(c.id),
                    "first_name": c.first_name,
                    "last_name": c.last_name,
                    "email": c.email,
                    "status": c.status
                }
                for c in cands
            ]
        finally:
            db.close()

    def get_candidate_by_email(self, email: str) -> Optional[Dict]:
        db = SessionLocal()
        try:
            c = db.query(Candidate).filter(Candidate.email == email).first()
            if not c:
                return None
            return {
                "id": str(c.id),
                "first_name": c.first_name,
                "last_name": c.last_name,
                "email": c.email,
                "status": c.status
            }
        finally:
            db.close()

    def list_open_jobs(self) -> List[Dict]:
        db = SessionLocal()
        try:
            jobs = db.query(Job).filter(Job.status == "open").all()
            return [
                {
                    "id": str(j.id),
                    "title": j.title,
                    "department": j.department,
                    "description": j.description
                }
                for j in jobs
            ]
        finally:
            db.close()


def get_ats_provider() -> BaseATSProvider:
    return NativeDatabaseATSProvider()
