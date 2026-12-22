"""Runtime initialization of the recommendation model."""

from pathlib import Path

from app.core.config import Settings


def initialize_recommender(settings: Settings):
    if settings.recommender_mode == "mock":
        return None

    if not settings.model_artifact_path:
        raise RuntimeError("MODEL_ARTIFACT_PATH is required")

    from app.ml.hybrid import HybridRecommender

    return HybridRecommender(Path(settings.model_artifact_path))


def get_model_version(model) -> str:
    if model is None:
        return "mock-v1"

    return model.model_version
