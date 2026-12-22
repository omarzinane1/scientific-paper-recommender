from sqlalchemy.orm import Session

from app.models.paper import Paper
from app.repositories.papers import PaperRepository
from app.repositories.ratings import RatingRepository
from app.schemas.papers import RankedPage, RankedPaperOut
from app.services.papers import paper_out


def _popularity_bounds(papers: list[Paper]) -> tuple[int, int]:
    if not papers:
        return (0, 1)
    values = [paper.popularity for paper in papers]
    return min(values), max(values)


def _norm_popularity(paper: Paper, lo: int, hi: int) -> float:
    span = hi - lo or 1
    return (paper.popularity - lo) / span


class RecommendationService:
    def __init__(self, db: Session, recommender=None) -> None:
        self.db = db
        self.recommender = recommender
        self.papers = PaperRepository(db)
        self.ratings = RatingRepository(db)

    def list(self, *, user_id, model_version: str) -> RankedPage:
        rating_history = self.ratings.list_for_user(user_id)
        ratings = {r.paper_id: r.value for r in rating_history}
        rated_ids = set(ratings)
        from sqlalchemy import select

        from app.models.onboarding import OnboardingQuestion, OnboardingSession

        asked_rows = self.db.execute(
            select(OnboardingQuestion.paper_id).where(
                OnboardingQuestion.session_id.in_(
                    select(OnboardingSession.id).where(
                        OnboardingSession.user_id == user_id
                    )
                )
            )
        ).all()
        excluded = rated_ids | {row[0] for row in asked_rows}

        if self.recommender is not None:
            ranked = self.recommender.recommend(
                answers={
                    r.paper_id: r.value
                    for r in [
                        item
                        for item in rating_history
                        if item.paper_id in self.recommender.row_by_id
                    ][:100]
                },
                limit=10,
                excluded_ids=excluded,
            )

            paper_ids = [item.paper_id for item in ranked]
            favorites = self.papers.favorites_for(user_id, paper_ids)

            papers = {
                paper.id: paper
                for paper in self.db.scalars(
                    select(Paper).where(Paper.id.in_(paper_ids))
                ).all()
            }

            items = [
                RankedPaperOut(
                    paper=paper_out(
                        papers[item.paper_id],
                        rating=None,
                        is_favorite=item.paper_id in favorites,
                    ),
                    rank=rank,
                    score=item.score,
                    explanation=item.explanation,
                    model_version=self.recommender.model_version,
                )
                for rank, item in enumerate(ranked, start=1)
            ]

            total = self.recommender.catalog_size - sum(
                paper_id in self.recommender.row_by_id for paper_id in excluded
            )

            return RankedPage(
                items=items,
                page=1,
                limit=10,
                total=total,
            )

        candidates = [p for p in self.db.query(Paper).all() if p.id not in excluded]
        lo, hi = _popularity_bounds(candidates)

        affinity: dict[str, int] = {}
        for paper_id, value in ratings.items():
            paper = self.papers.get(paper_id)
            if paper is None:
                continue
            delta = 1 if value == "like" else -1
            for category in paper.categories or []:
                affinity[category] = affinity.get(category, 0) + delta

        scored: list[tuple[float, Paper, str | None]] = []
        for paper in candidates:
            aff = sum(affinity.get(c, 0) for c in (paper.categories or []))
            semantic = max(-1.0, min(1.0, aff / 2))
            score = 0.62 * _norm_popularity(paper, lo, hi) + 0.28 * semantic + 0.1
            explanation = self._explain(paper, affinity, bool(ratings))
            scored.append((score, paper, explanation))

        scored.sort(key=lambda item: (-item[0], item[1].id))
        top = scored[:10]
        favorites = self.papers.favorites_for(
            user_id, [paper.id for _, paper, _ in top]
        )
        items = []
        for index, (score, paper, explanation) in enumerate(top, start=1):
            items.append(
                RankedPaperOut(
                    paper=paper_out(
                        paper,
                        rating=None,
                        is_favorite=paper.id in favorites,
                    ),
                    rank=index,
                    score=max(0.0, min(1.0, score)),
                    explanation=explanation,
                    model_version=model_version,
                )
            )
        return RankedPage(items=items, page=1, limit=10, total=len(candidates))

    def _explain(
        self, paper: Paper, affinity: dict[str, int], has_ratings: bool
    ) -> str:
        if not has_ratings:
            return "Sélection fondée sur la popularité du catalogue, avant tout retour."
        liked = [c for c in (paper.categories or []) if affinity.get(c, 0) > 0]
        if liked:
            names = ", ".join(liked)
            return f"Proche des catégories que vous avez jugées pertinentes : {names}."
        disliked = [c for c in (paper.categories or []) if affinity.get(c, 0) < 0]
        if disliked and len(disliked) == len(paper.categories or []):
            return "Proposé pour diversifier vos catégories habituelles."
        return "Sélection équilibrée à partir de vos évaluations."
