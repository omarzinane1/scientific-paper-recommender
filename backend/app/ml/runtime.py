from functools import lru_cache
from pathlib import Path

from app.core.config import get_settings


@lru_cache(maxsize=1)
def get_hybrid_model():
    from app.ml.hybrid import HybridRecommender

    settings = get_settings()

    if settings.recommender_mode != "hybrid":
        raise RuntimeError("Hybrid mode is not enabled")

    if not settings.model_artifact_path:
        raise RuntimeError("MODEL_ARTIFACT_PATH is required")

    return HybridRecommender(
        Path(settings.model_artifact_path)
    )


def get_model_version() -> str:
    if get_settings().recommender_mode == "mock":
        return "mock-v1"

    return get_hybrid_model().model_version
