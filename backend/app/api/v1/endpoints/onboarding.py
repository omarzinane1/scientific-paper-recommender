from fastapi import APIRouter, Request

from app.api.deps import AuthDep, DbDep, RecommenderDep, SettingsDep
from app.core.security import require_csrf
from app.schemas.onboarding import (
    AnswerIn,
    AnswerOut,
    NextQuestionOut,
    OnboardingSessionOut,
    StartOnboardingIn,
)
from app.services.onboarding import OnboardingService

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


@router.get("/sessions/active")
def active_session(
    context: AuthDep, db: DbDep, settings: SettingsDep, recommender: RecommenderDep
):
    session = OnboardingService(db, settings, recommender).current(context.user.id)
    return session


@router.post("/sessions", response_model=OnboardingSessionOut)
def start_session(
    payload: StartOnboardingIn,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
    recommender: RecommenderDep,
) -> OnboardingSessionOut:
    require_csrf(request, settings, context.session.csrf_hash)
    return OnboardingService(db, settings, recommender).start(
        context.user.id, payload.budget
    )


@router.post("/sessions/{session_id}/next", response_model=NextQuestionOut)
def next_question(
    session_id: str,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
    recommender: RecommenderDep,
) -> NextQuestionOut:
    require_csrf(request, settings, context.session.csrf_hash)
    return OnboardingService(db, settings, recommender).next(
        context.user.id, session_id
    )


@router.put("/sessions/{session_id}/answers/{question_id}", response_model=AnswerOut)
def answer_question(
    session_id: str,
    question_id: str,
    payload: AnswerIn,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
    recommender: RecommenderDep,
) -> AnswerOut:
    require_csrf(request, settings, context.session.csrf_hash)
    return OnboardingService(db, settings, recommender).answer(
        context.user.id, session_id, question_id, payload.value
    )


@router.post("/sessions/{session_id}/complete", response_model=OnboardingSessionOut)
def complete_session(
    session_id: str,
    request: Request,
    context: AuthDep,
    db: DbDep,
    settings: SettingsDep,
    recommender: RecommenderDep,
) -> OnboardingSessionOut:
    require_csrf(request, settings, context.session.csrf_hash)
    return OnboardingService(db, settings, recommender).complete(
        context.user.id, session_id
    )
