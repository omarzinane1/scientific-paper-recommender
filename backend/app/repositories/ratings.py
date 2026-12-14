from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.rating import Rating
from app.utils.time import utcnow


class RatingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id, paper_id: str) -> Rating | None:
        return self.db.scalar(
            select(Rating).where(Rating.user_id == user_id, Rating.paper_id == paper_id)
        )

    def upsert(self, user_id, paper_id: str, value: str) -> Rating:
        rating = self.get(user_id, paper_id)
        if rating is None:
            rating = Rating(user_id=user_id, paper_id=paper_id, value=value)
            self.db.add(rating)
        else:
            rating.value = value
            rating.updated_at = utcnow()
        self.db.flush()
        return rating

    def delete(self, user_id, paper_id: str) -> None:
        self.db.execute(
            delete(Rating).where(Rating.user_id == user_id, Rating.paper_id == paper_id)
        )

    def list_for_user(self, user_id) -> list[Rating]:
        return list(
            self.db.scalars(
                select(Rating)
                .where(Rating.user_id == user_id)
                .order_by(Rating.updated_at.desc())
            ).all()
        )
