from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    display_name: str
    role: Literal["user", "admin"]
    onboarding_completed: bool


class UserEnvelope(BaseModel):
    user: UserOut


class CsrfOut(BaseModel):
    csrf_token: str


class AuthOut(UserEnvelope):
    csrf_token: str


class ErrorBody(BaseModel):
    code: str
    message: str
    fields: dict[str, str] | None = None
    request_id: str


class ErrorEnvelope(BaseModel):
    error: ErrorBody


class HealthOut(BaseModel):
    status: Literal["ready", "not_ready"]
    checked_at: datetime | None = None


class RegisterIn(BaseModel):
    email: str
    display_name: str
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


class PatchMeIn(BaseModel):
    display_name: str


class DeleteMeIn(BaseModel):
    password: str
