from fastapi import APIRouter

from app.api.deps import AuthDep, DbDep
from app.schemas.papers import ProfileOut, RatingHistoryPage
from app.services.papers import PaperService

router = APIRouter(tags=["profile"])


@router.get("/me/profile", response_model=ProfileOut)
def get_profile(context: AuthDep, db: DbDep) -> ProfileOut:
    return PaperService(db).profile(user_id=context.user.id, model_version="mock-v1")


@router.get("/me/profile/history", response_model=RatingHistoryPage)
def get_history(context: AuthDep, db: DbDep) -> RatingHistoryPage:
    return PaperService(db).history(user_id=context.user.id)
