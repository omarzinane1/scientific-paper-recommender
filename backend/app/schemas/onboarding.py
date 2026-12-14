from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.papers import PaperOut


class OnboardingSessionOut(BaseModel):
    id: str
    status: Literal["active", "completed"]
    budget: int
    asked_count: int
    answered_count: int
    usable_count: int
    can_finish: bool
    model_version: str


class QuestionOut(BaseModel):
    id: str
    position: int
    paper: PaperOut


class NextQuestionOut(BaseModel):
    session: OnboardingSessionOut
    question: QuestionOut | None


class StartOnboardingIn(BaseModel):
    budget: int = Field(default=5, ge=0, le=20)


class AnswerIn(BaseModel):
    value: Literal["like", "dislike", "skip"]


class AnswerOut(BaseModel):
    session: OnboardingSessionOut
    question_id: str
    value: Literal["like", "dislike", "skip"]
