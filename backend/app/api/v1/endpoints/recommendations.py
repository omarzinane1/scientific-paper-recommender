from fastapi import APIRouter

from app.api.deps import AuthDep, DbDep, ModelVersionDep, RecommenderDep
from app.schemas.papers import RankedPage
from app.services.recommendations import RecommendationService

router = APIRouter(tags=["recommendations"])


@router.get("/recommendations", response_model=RankedPage)
def list_recommendations(
    context: AuthDep,
    db: DbDep,
    recommender: RecommenderDep,
    model_version: ModelVersionDep,
) -> RankedPage:
    return RecommendationService(db, recommender).list(
        user_id=context.user.id,
        model_version=model_version,
    )
