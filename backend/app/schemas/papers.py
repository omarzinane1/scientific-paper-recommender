from datetime import date
from typing import Literal

from pydantic import BaseModel


class PaperOut(BaseModel):
    id: str
    title: str
    abstract: str
    authors: list[str]
    categories: list[str]
    published_at: date | None
    source_url: str
    my_rating: Literal["like", "dislike"] | None = None
    is_favorite: bool = False


class PageMeta(BaseModel):
    page: int
    limit: int
    total: int


class PaperPage(BaseModel):
    items: list[PaperOut]
    page: int
    limit: int
    total: int


class RatingIn(BaseModel):
    value: Literal["like", "dislike"]


class RatingOut(BaseModel):
    paper_id: str
    value: Literal["like", "dislike"] | None


class FavoriteOut(BaseModel):
    paper_id: str
    is_favorite: bool


class RankedPaperOut(BaseModel):
    paper: PaperOut
    rank: int
    score: float
    explanation: str | None = None
    model_version: str


class RankedPage(BaseModel):
    items: list[RankedPaperOut]
    page: int
    limit: int
    total: int


class ProfileOut(BaseModel):
    interests: list[str]
    model_version: str


class RatingHistoryEntry(BaseModel):
    paper: PaperOut
    value: Literal["like", "dislike"]


class RatingHistoryPage(BaseModel):
    items: list[RatingHistoryEntry]
    page: int
    limit: int
    total: int


class ExperimentOut(BaseModel):
    id: str
    method: str
    budget: int
    metrics: dict[str, float]
    model_version: str
    created_at: str


class ExperimentPage(BaseModel):
    items: list[ExperimentOut]
    page: int
    limit: int
    total: int
