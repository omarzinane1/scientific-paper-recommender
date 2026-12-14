from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models.paper import Paper
from app.repositories.favorites import FavoriteRepository
from app.repositories.papers import PaperRepository
from app.repositories.ratings import RatingRepository
from app.schemas.papers import (
    FavoriteOut,
    PaperOut,
    PaperPage,
    ProfileOut,
    RatingHistoryEntry,
    RatingHistoryPage,
    RatingOut,
)


def paper_out(
    paper: Paper, *, rating: str | None = None, is_favorite: bool = False
) -> PaperOut:
    return PaperOut(
        id=paper.id,
        title=paper.title,
        abstract=paper.abstract,
        authors=paper.authors or [],
        categories=paper.categories or [],
        published_at=paper.published_at,
        source_url=paper.source_url,
        my_rating=rating,
        is_favorite=is_favorite,
    )


class PaperService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.papers = PaperRepository(db)
        self.ratings = RatingRepository(db)
        self.favorites = FavoriteRepository(db)

    def _require_paper(self, paper_id: str) -> Paper:
        paper = self.papers.get(paper_id)
        if paper is None:
            raise ApiError(404, "NOT_FOUND", "Article introuvable.")
        return paper

    def list_papers(
        self,
        *,
        user_id,
        q: str,
        category: str,
        sort: str,
        page: int,
        limit: int,
    ) -> PaperPage:
        if sort not in {"relevance", "recent", "title"}:
            raise ApiError(
                422, "VALIDATION_ERROR", "Tri invalide.", {"sort": "Valeur invalide."}
            )
        page = max(1, page)
        limit = min(50, max(1, limit))
        items, total = self.papers.search(
            q=q.strip(), category=category.strip(), sort=sort, page=page, limit=limit
        )
        ids = [paper.id for paper in items]
        ratings = self.papers.ratings_for(user_id, ids)
        favorites = self.papers.favorites_for(user_id, ids)
        return PaperPage(
            items=[
                paper_out(p, rating=ratings.get(p.id), is_favorite=p.id in favorites)
                for p in items
            ],
            page=page,
            limit=limit,
            total=total,
        )

    def categories(self) -> list[str]:
        return self.papers.categories_list()

    def get_paper(self, *, user_id, paper_id: str) -> PaperOut:
        paper = self._require_paper(paper_id)
        rating = self.ratings.get(user_id, paper_id)
        return paper_out(
            paper,
            rating=rating.value if rating else None,
            is_favorite=self.favorites.has(user_id, paper_id),
        )

    def rate(self, *, user_id, paper_id: str, value: str | None) -> RatingOut:
        self._require_paper(paper_id)
        if value is None:
            self.ratings.delete(user_id, paper_id)
        else:
            self.ratings.upsert(user_id, paper_id, value)
        self.db.commit()
        return RatingOut(paper_id=paper_id, value=value)

    def list_favorites(self, *, user_id) -> list[PaperOut]:
        ids = self.favorites.ids_for_user(user_id)
        if not ids:
            return []
        papers = [self.papers.get(paper_id) for paper_id in ids]
        items = [paper for paper in papers if paper is not None]
        ratings = self.papers.ratings_for(user_id, ids)
        return [paper_out(p, rating=ratings.get(p.id), is_favorite=True) for p in items]

    def add_favorite(self, *, user_id, paper_id: str) -> FavoriteOut:
        self._require_paper(paper_id)
        self.favorites.add(user_id, paper_id)
        self.db.commit()
        return FavoriteOut(paper_id=paper_id, is_favorite=True)

    def remove_favorite(self, *, user_id, paper_id: str) -> FavoriteOut:
        self._require_paper(paper_id)
        self.favorites.remove(user_id, paper_id)
        self.db.commit()
        return FavoriteOut(paper_id=paper_id, is_favorite=False)

    def profile(self, *, user_id, model_version: str) -> ProfileOut:
        ratings = self.ratings.list_for_user(user_id)
        counts: dict[str, int] = {}
        for rating in ratings:
            if rating.value != "like":
                continue
            paper = self.papers.get(rating.paper_id)
            if paper is None:
                continue
            for category in paper.categories or []:
                counts[category] = counts.get(category, 0) + 1
        interests = [
            name
            for name, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[
                :4
            ]
        ]
        return ProfileOut(interests=interests, model_version=model_version)

    def history(self, *, user_id) -> RatingHistoryPage:
        ratings = self.ratings.list_for_user(user_id)
        items: list[RatingHistoryEntry] = []
        ids = [rating.paper_id for rating in ratings]
        favorites = self.papers.favorites_for(user_id, ids)
        for rating in ratings:
            paper = self.papers.get(rating.paper_id)
            if paper is None:
                continue
            items.append(
                RatingHistoryEntry(
                    paper=paper_out(
                        paper,
                        rating=rating.value,
                        is_favorite=paper.id in favorites,
                    ),
                    value=rating.value,  # type: ignore[arg-type]
                )
            )
        return RatingHistoryPage(items=items, page=1, limit=50, total=len(items))
