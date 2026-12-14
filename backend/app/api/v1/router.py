from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    auth,
    me,
    onboarding,
    papers,
    profile,
    recommendations,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(papers.router)
api_router.include_router(onboarding.router)
api_router.include_router(recommendations.router)
api_router.include_router(profile.router)
api_router.include_router(admin.router)
