from fastapi import APIRouter

from app.api.agent import router as agent_router
from app.api.auth import router as auth_router
from app.api.candidates import router as candidates_router
from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.api.interviews import router as interviews_router
from app.api.jobs import router as jobs_router
from app.api.match import router as match_router
from app.api.matches import router as matches_router
from app.api.rag import router as rag_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(candidates_router, prefix="/candidates", tags=["candidates"])
api_router.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
api_router.include_router(match_router, tags=["match"])
api_router.include_router(matches_router, prefix="/matches", tags=["matches"])
api_router.include_router(interviews_router, prefix="/interviews", tags=["interviews"])
api_router.include_router(agent_router, prefix="/agent", tags=["agent"])
api_router.include_router(documents_router, prefix="/documents", tags=["documents"])
api_router.include_router(rag_router, prefix="/rag", tags=["rag"])
