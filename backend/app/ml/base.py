from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class CandidatePaper:
    paper_id: str
    categories: list[str]
    popularity: int


@dataclass(frozen=True)
class Feedback:
    paper_id: str
    value: str  # "like" | "dislike"
    categories: list[str]


@dataclass(frozen=True)
class RankedCandidate:
    paper_id: str
    score: float
    explanation: str | None = None


class RecommenderEngine(Protocol):
    model_version: str

    def select_next(
        self,
        *,
        candidates: list[CandidatePaper],
        asked_ids: set[str],
        feedback: list[Feedback],
    ) -> str | None:
        """Return the next paper_id to ask, or None."""

    def recommend(
        self,
        *,
        candidates: list[CandidatePaper],
        feedback: list[Feedback],
        limit: int,
    ) -> list[RankedCandidate]:
        """Return ranked paper_ids with scores."""
