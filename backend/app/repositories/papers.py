from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session

from app.models.favorite import Favorite
from app.models.paper import Paper
from app.models.rating import Rating


class PaperRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def search(
        self,
        *,
        q: str,
        category: str,
        sort: str,
        page: int,
        limit: int,
    ) -> tuple[list[Paper], int]:
        stmt = select(Paper)
        count_stmt = select(func.count()).select_from(Paper)

        if category:
            like = f'%"{category}"%'
            category_filter = cast(Paper.categories, String).like(like)
            stmt = stmt.where(category_filter)
            count_stmt = count_stmt.where(category_filter)

        if q:
            pattern = f"%{q.lower()}%"
            predicate = or_(
                func.lower(Paper.title).like(pattern),
                func.lower(Paper.abstract).like(pattern),
                func.lower(Paper.id).like(pattern),
            )
            stmt = stmt.where(predicate)
            count_stmt = count_stmt.where(predicate)

        total = int(self.db.scalar(count_stmt) or 0)

        if sort == "recent":
            stmt = stmt.order_by(Paper.published_at.desc().nulls_last(), Paper.id)
        elif sort == "title":
            stmt = stmt.order_by(Paper.title.asc(), Paper.id)
        else:
            stmt = stmt.order_by(
                Paper.popularity.desc(),
                Paper.published_at.desc().nulls_last(),
                Paper.id,
            )

        stmt = stmt.offset((page - 1) * limit).limit(limit)
        return list(self.db.scalars(stmt).all()), total

    def categories_list(self) -> list[str]:
        rows = self.db.scalars(select(Paper.categories)).all()
        values = {item for row in rows for item in (row or [])}
        return sorted(values)

    def get(self, paper_id: str) -> Paper | None:
        return self.db.get(Paper, paper_id)

    def ratings_for(self, user_id, paper_ids: list[str]) -> dict[str, str]:
        if not paper_ids:
            return {}
        rows = self.db.execute(
            select(Rating.paper_id, Rating.value).where(
                Rating.user_id == user_id, Rating.paper_id.in_(paper_ids)
            )
        ).all()
        return {paper_id: value for paper_id, value in rows}

    def favorites_for(self, user_id, paper_ids: list[str]) -> set[str]:
        if not paper_ids:
            return set()
        rows = self.db.scalars(
            select(Favorite.paper_id).where(
                Favorite.user_id == user_id, Favorite.paper_id.in_(paper_ids)
            )
        ).all()
        return set(rows)
