from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.services.auth import AuthContext, AuthService


def get_db(request: Request) -> Generator[Session, None, None]:
    factory = request.app.state.session_factory
    db = factory()
    try:
        yield db
    finally:
        db.close()


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_auth_context(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> AuthContext:
    raw_token = request.cookies.get(settings.cookie_name)
    if not raw_token:
        raise ApiError(401, "UNAUTHENTICATED", "Session absente ou expirée.")
    return AuthService(db, settings).authenticate(raw_token)


DbDep = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_app_settings)]
AuthDep = Annotated[AuthContext, Depends(get_auth_context)]


def get_recommender(request: Request):
    return request.app.state.recommender


def get_current_model_version(request: Request) -> str:
    return request.app.state.model_version


RecommenderDep = Annotated[
    object,
    Depends(get_recommender),
]

ModelVersionDep = Annotated[
    str,
    Depends(get_current_model_version),
]
