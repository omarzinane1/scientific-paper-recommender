from fastapi import APIRouter

from app.api.deps import AuthDep, DbDep, SettingsDep
from app.schemas.papers import RankedPage
from app.services.recommendations import RecommendationService

router = APIRouter(tags=["recommendations"])


@router.get("/recommendations", response_model=RankedPage)
def list_recommendations(
    context: AuthDep, db: DbDep, settings: SettingsDep
) -> RankedPage:
    version = "mock-v1"
    return RecommendationService(db).list(
        user_id=context.user.id, model_version=version
    )
