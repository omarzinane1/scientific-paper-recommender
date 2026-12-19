"""Adapter for the full-scale hybrid recommendation model."""

from collections.abc import Mapping
from pathlib import Path

from research_model.embeddings.loader import load_artifacts
from research_model.recommenders.engine import RecommendationEngine

from app.ml.base import RankedCandidate


class HybridRecommender:
    def __init__(self, artifact_path: str | Path) -> None:
        artifacts = load_artifacts(artifact_path)

        self.model_version = artifacts.model_version
        self.catalog = artifacts.catalog

        self.paper_ids = artifacts.index["arxiv_id"].tolist()
        self.row_by_id = {
            paper_id: row
            for row, paper_id in enumerate(self.paper_ids)
        }

        self.engine = RecommendationEngine(
            artifacts.matrix,
            artifacts.theta,
            artifacts.popularity,
            artifacts.weights,
            artifacts.strength,
        )

    def _encode(
        self,
        answers: Mapping[str, str],
    ) -> dict[int, str]:
        encoded = {}

        for paper_id, value in answers.items():
            if value not in {"like", "dislike", "skip"}:
                raise ValueError("Invalid feedback")

            if paper_id in self.row_by_id:
                encoded[self.row_by_id[paper_id]] = value

        return encoded

    def select_next(
        self,
        *,
        answers: Mapping[str, str],
        budget: int = 5,
    ) -> str | None:
        if not isinstance(budget, int) or not 0 <= budget <= 20:
            raise ValueError("Invalid budget")

        if len(answers) >= budget:
            return None

        row = self.engine.next_question(
            self._encode(answers),
            budget=budget,
        )

        if row is None:
            return None

        return self.paper_ids[row]

    def recommend(
        self,
        *,
        answers: Mapping[str, str],
        limit: int = 10,
    ) -> list[RankedCandidate]:
        ranked = self.engine.recommend(
            self._encode(answers),
            k=limit,
        )

        return [
            RankedCandidate(
                paper_id=self.paper_ids[row],
                score=score,
                explanation=None,
            )
            for row, score in ranked
        ]

    @property
    def catalog_size(self) -> int:
        return len(self.paper_ids)
