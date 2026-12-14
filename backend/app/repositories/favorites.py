from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.favorite import Favorite


class FavoriteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def ids_for_user(self, user_id) -> list[str]:
        return list(
            self.db.scalars(
                select(Favorite.paper_id)
                .where(Favorite.user_id == user_id)
                .order_by(Favorite.created_at.desc())
            ).all()
        )

    def has(self, user_id, paper_id: str) -> bool:
        return (
            self.db.scalar(
                select(Favorite.id).where(
                    Favorite.user_id == user_id, Favorite.paper_id == paper_id
                )
            )
            is not None
        )

    def add(self, user_id, paper_id: str) -> None:
        if self.has(user_id, paper_id):
            return
        self.db.add(Favorite(user_id=user_id, paper_id=paper_id))
        self.db.flush()

    def remove(self, user_id, paper_id: str) -> None:
        self.db.execute(
            delete(Favorite).where(
                Favorite.user_id == user_id, Favorite.paper_id == paper_id
            )
        )
