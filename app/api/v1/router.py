from fastapi import APIRouter
from app.api.v1.endpoints.agents import router as agents_router
from app.api.v1.endpoints.candidates import router as candidates_router
from app.api.v1.endpoints.jobs import router as jobs_router
from app.api.v1.endpoints.interviews import router as interviews_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(agents_router)
api_v1_router.include_router(candidates_router)
api_v1_router.include_router(jobs_router)
api_v1_router.include_router(interviews_router)
