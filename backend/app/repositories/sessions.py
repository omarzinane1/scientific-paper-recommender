from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.core.security import hash_token, new_token
from app.models.auth_session import AuthSession
from app.utils.time import utcnow


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self, user_id: object, settings: Settings
    ) -> tuple[AuthSession, str, str]:
        raw_token = new_token()
        raw_csrf = new_token()
        now = utcnow()
        session = AuthSession(
            token_hash=hash_token(raw_token),
            csrf_hash=hash_token(raw_csrf),
            user_id=user_id,
            created_at=now,
            last_seen_at=now,
            expires_at=now + timedelta(hours=settings.session_absolute_hours),
        )
        self.db.add(session)
        self.db.flush()
        return session, raw_token, raw_csrf

    def get_by_token(self, raw_token: str) -> AuthSession | None:
        return self.db.scalar(
            select(AuthSession)
            .where(AuthSession.token_hash == hash_token(raw_token))
            .options(joinedload(AuthSession.user))
        )

    def revoke(self, session: AuthSession, when: datetime | None = None) -> None:
        if session.revoked_at is None:
            session.revoked_at = when or utcnow()

    def revoke_by_raw_token(self, raw_token: str) -> None:
        session = self.get_by_token(raw_token)
        if session is not None:
            self.revoke(session)

    def rotate_csrf(self, session: AuthSession) -> str:
        raw_csrf = new_token()
        session.csrf_hash = hash_token(raw_csrf)
        return raw_csrf

    def touch(self, session: AuthSession, when: datetime) -> None:
        session.last_seen_at = when

    def delete_for_user(self, user_id: object) -> None:
        self.db.execute(delete(AuthSession).where(AuthSession.user_id == user_id))
