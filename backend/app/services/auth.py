import re
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.security import (
    hash_password,
    normalize_email,
    verify_password,
)
from app.models.auth_session import AuthSession
from app.models.user import User
from app.repositories.sessions import SessionRepository
from app.repositories.users import UserRepository
from app.utils.time import ensure_utc, utcnow

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


@dataclass
class AuthContext:
    session: AuthSession
    user: User


class AuthService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.users = UserRepository(db)
        self.sessions = SessionRepository(db)

    def _role_for(self, email: str) -> str:
        return "admin" if email in self.settings.admin_email_set else "user"

    def _validate_registration(
        self, display_name: str, email: str, password: str
    ) -> tuple[str, str]:
        fields: dict[str, str] = {}
        name = display_name.strip()
        normalized = normalize_email(email)

        if len(name) < 2:
            fields["display_name"] = "Indiquez au moins 2 caractères."
        if len(name) > 80:
            fields["display_name"] = "Le nom ne doit pas dépasser 80 caractères."
        if not EMAIL_RE.match(normalized):
            fields["email"] = "Format d’email invalide."
        if len(password) < self.settings.password_min_length:
            fields["password"] = (
                "Le mot de passe doit contenir au moins "
                f"{self.settings.password_min_length} caractères."
            )
        elif len(password) > self.settings.password_max_length:
            fields["password"] = (
                "Le mot de passe ne doit pas dépasser "
                f"{self.settings.password_max_length} caractères."
            )

        if fields:
            raise ApiError(
                422, "VALIDATION_ERROR", "Vérifiez les champs du formulaire.", fields
            )
        return name, normalized

    def register(
        self, display_name: str, email: str, password: str
    ) -> tuple[User, AuthSession, str, str]:
        name, normalized = self._validate_registration(display_name, email, password)
        if self.users.get_by_email(normalized) is not None:
            raise ApiError(
                409,
                "EMAIL_TAKEN",
                "Un compte existe déjà pour cet email.",
            )

        user = self.users.create(
            email=normalized,
            display_name=name,
            password_hash=hash_password(password),
            role=self._role_for(normalized),
        )
        session, raw_token, raw_csrf = self.sessions.create(user.id, self.settings)
        self.db.commit()
        return user, session, raw_token, raw_csrf

    def login(self, email: str, password: str) -> tuple[User, AuthSession, str, str]:
        fields: dict[str, str] = {}
        normalized = normalize_email(email)
        if not normalized:
            fields["email"] = "Email requis."
        if not password:
            fields["password"] = "Mot de passe requis."
        if fields:
            raise ApiError(
                422,
                "VALIDATION_ERROR",
                "Renseignez un email et un mot de passe.",
                fields,
            )

        user = self.users.get_by_email(normalized)
        if user is None or not verify_password(password, user.password_hash):
            raise ApiError(
                401,
                "UNAUTHENTICATED",
                "Email ou mot de passe incorrect.",
            )

        session, raw_token, raw_csrf = self.sessions.create(user.id, self.settings)
        self.db.commit()
        return user, session, raw_token, raw_csrf

    def authenticate(self, raw_token: str | None) -> AuthContext:
        if not raw_token:
            raise ApiError(401, "UNAUTHENTICATED", "Session absente ou expirée.")

        session = self.sessions.get_by_token(raw_token)
        if session is None or session.revoked_at is not None:
            raise ApiError(401, "UNAUTHENTICATED", "Session absente ou expirée.")

        now = utcnow()
        expires_at = ensure_utc(session.expires_at)
        last_seen_at = ensure_utc(session.last_seen_at)

        if now >= expires_at:
            self.sessions.revoke(session, now)
            self.db.commit()
            raise ApiError(401, "UNAUTHENTICATED", "Session absente ou expirée.")

        idle_limit = timedelta(minutes=self.settings.session_idle_minutes)
        if now - last_seen_at >= idle_limit:
            self.sessions.revoke(session, now)
            self.db.commit()
            raise ApiError(401, "UNAUTHENTICATED", "Session absente ou expirée.")

        if now - last_seen_at > timedelta(seconds=60):
            self.sessions.touch(session, now)
            self.db.commit()

        return AuthContext(session=session, user=session.user)

    def rotate_csrf(self, context: AuthContext) -> str:
        raw_csrf = self.sessions.rotate_csrf(context.session)
        self.db.commit()
        return raw_csrf

    def logout(self, context: AuthContext) -> None:
        self.sessions.revoke(context.session)
        self.db.commit()

    def update_display_name(self, context: AuthContext, display_name: str) -> User:
        name = display_name.strip()
        if len(name) < 2:
            raise ApiError(
                422,
                "VALIDATION_ERROR",
                "Vérifiez les champs du formulaire.",
                {"display_name": "Indiquez au moins 2 caractères."},
            )
        if len(name) > 80:
            raise ApiError(
                422,
                "VALIDATION_ERROR",
                "Vérifiez les champs du formulaire.",
                {"display_name": "Le nom ne doit pas dépasser 80 caractères."},
            )
        context.user.display_name = name
        self.db.commit()
        self.db.refresh(context.user)
        return context.user

    def delete_account(self, context: AuthContext, password: str) -> None:
        if not password or not verify_password(password, context.user.password_hash):
            raise ApiError(403, "INVALID_PASSWORD", "Mot de passe incorrect.")
        self.sessions.delete_for_user(context.user.id)
        self.users.delete(context.user)
        self.db.commit()
