from fastapi import APIRouter

from app.api.routes import applications, auth, health, profile, runs

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(applications.router)
api_router.include_router(runs.router)
