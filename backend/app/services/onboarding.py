import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ApiError
from app.models.onboarding import (
    OnboardingAnswer,
    OnboardingQuestion,
    OnboardingSession,
)
from app.models.paper import Paper
from app.models.user import User
from app.repositories.papers import PaperRepository
from app.repositories.ratings import RatingRepository
from app.schemas.onboarding import (
    AnswerOut,
    NextQuestionOut,
    OnboardingSessionOut,
    QuestionOut,
)
from app.services.papers import paper_out
from app.utils.time import utcnow


def _session_out(session: OnboardingSession) -> OnboardingSessionOut:
    return OnboardingSessionOut(
        id=str(session.id),
        status=session.status,  # type: ignore[arg-type]
        budget=session.budget,
        asked_count=session.asked_count,
        answered_count=session.answered_count,
        usable_count=session.usable_count,
        can_finish=session.status == "active",
        model_version=session.model_version,
    )


class OnboardingService:
    def __init__(self, db: Session, settings: Settings, recommender=None) -> None:
        self.db = db
        self.settings = settings
        self.recommender = recommender
        self.papers = PaperRepository(db)
        self.ratings = RatingRepository(db)

    def _get_active(self, user_id) -> OnboardingSession | None:
        return self.db.scalar(
            select(OnboardingSession)
            .where(
                OnboardingSession.user_id == user_id,
                OnboardingSession.status == "active",
            )
            .order_by(OnboardingSession.created_at.desc())
        )

    def _lock_user(self, user_id) -> None:
        self.db.scalar(select(User).where(User.id == user_id).with_for_update())

    def _get_session(self, user_id, session_id: str) -> OnboardingSession:
        try:
            sid = uuid.UUID(session_id)
        except ValueError as exc:
            raise ApiError(404, "NOT_FOUND", "Session introuvable.") from exc
        self._lock_user(user_id)

        session = self.db.scalar(
            select(OnboardingSession)
            .where(
                OnboardingSession.id == sid,
                OnboardingSession.user_id == user_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if session is None or session.user_id != user_id:
            raise ApiError(404, "NOT_FOUND", "Session introuvable.")
        return session

    def current(self, user_id) -> OnboardingSessionOut | None:
        session = self._get_active(user_id)
        return _session_out(session) if session else None

    def start(self, user_id, budget: int) -> OnboardingSessionOut:
        self._lock_user(user_id)
        existing = self._get_active(user_id)
        if existing is not None:
            return _session_out(existing)
        status = "completed" if budget == 0 else "active"
        session = OnboardingSession(
            user_id=user_id,
            status=status,
            budget=budget,
            model_version=(
                self.recommender.model_version
                if self.recommender is not None
                else "mock-v1"
            ),
            completed_at=utcnow() if status == "completed" else None,
        )
        self.db.add(session)
        if status == "completed":
            self._mark_user_completed(user_id)
        self.db.commit()
        self.db.refresh(session)
        return _session_out(session)

    def _mark_user_completed(self, user_id) -> None:
        user = self.db.get(User, user_id)
        if user:
            user.onboarding_completed = True

    def _pending_question(
        self, session: OnboardingSession
    ) -> OnboardingQuestion | None:
        return self.db.scalar(
            select(OnboardingQuestion).where(
                OnboardingQuestion.session_id == session.id,
                OnboardingQuestion.status == "pending",
            )
        )

    def _asked_paper_ids(self, session: OnboardingSession) -> set[str]:
        rows = self.db.scalars(
            select(OnboardingQuestion.paper_id).where(
                OnboardingQuestion.session_id == session.id
            )
        ).all()
        return set(rows)

    def _select_next_paper(self, user_id, session: OnboardingSession) -> Paper | None:
        asked = self._asked_paper_ids(session)
        rated = {r.paper_id for r in self.ratings.list_for_user(user_id)}
        excluded = asked | rated

        if self.recommender is not None:
            if session.model_version != self.recommender.model_version:
                raise ApiError(
                    409,
                    "CONFLICT",
                    "Session created with another model version.",
                )

            answers = dict(
                self.db.execute(
                    select(
                        OnboardingQuestion.paper_id,
                        OnboardingAnswer.value,
                    )
                    .join(
                        OnboardingAnswer,
                        OnboardingAnswer.question_id == OnboardingQuestion.id,
                    )
                    .where(OnboardingQuestion.session_id == session.id)
                ).all()
            )

            historical_ids = set(
                self.db.scalars(
                    select(OnboardingQuestion.paper_id)
                    .join(
                        OnboardingSession,
                        OnboardingSession.id == OnboardingQuestion.session_id,
                    )
                    .where(OnboardingSession.user_id == user_id)
                ).all()
            )

            paper_id = self.recommender.select_next(
                answers=answers,
                budget=session.budget,
                excluded_ids=excluded | historical_ids,
            )

            if paper_id is None:
                return None

            return self.db.get(Paper, paper_id)

        candidates = self.db.scalars(select(Paper)).all()
        candidates = [p for p in candidates if p.id not in excluded]
        if not candidates:
            return None
        # popularity-first, stable
        candidates.sort(key=lambda p: (-p.popularity, p.id))
        # avoid repeating categories when possible
        asked_rows = self.db.scalars(
            select(OnboardingQuestion).where(
                OnboardingQuestion.session_id == session.id
            )
        ).all()
        seen_cats: dict[str, int] = {}
        for q in asked_rows:
            paper = self.db.get(Paper, q.paper_id)
            if not paper:
                continue
            for c in paper.categories or []:
                seen_cats[c] = seen_cats.get(c, 0) + 1

        def score(p: Paper) -> tuple[int, int, str]:
            redundancy = sum(seen_cats.get(c, 0) for c in (p.categories or []))
            return (redundancy, -p.popularity, p.id)

        candidates.sort(key=score)
        return candidates[0]

    def next(self, user_id, session_id: str) -> NextQuestionOut:
        session = self._get_session(user_id, session_id)
        if session.status != "active":
            return NextQuestionOut(session=_session_out(session), question=None)

        pending = self._pending_question(session)
        if pending is not None:
            paper = self.db.get(Paper, pending.paper_id)
            if paper is None:
                raise ApiError(404, "NOT_FOUND", "Article introuvable.")
            return NextQuestionOut(
                session=_session_out(session),
                question=QuestionOut(
                    id=str(pending.id),
                    position=pending.position,
                    paper=paper_out(paper),
                ),
            )

        if session.asked_count >= session.budget:
            return NextQuestionOut(session=_session_out(session), question=None)

        paper = self._select_next_paper(user_id, session)
        if paper is None:
            return NextQuestionOut(session=_session_out(session), question=None)

        question = OnboardingQuestion(
            session_id=session.id,
            paper_id=paper.id,
            position=session.asked_count + 1,
            status="pending",
        )
        self.db.add(question)
        session.asked_count += 1
        self.db.commit()
        self.db.refresh(question)
        self.db.refresh(session)
        return NextQuestionOut(
            session=_session_out(session),
            question=QuestionOut(
                id=str(question.id), position=question.position, paper=paper_out(paper)
            ),
        )

    def answer(
        self, user_id, session_id: str, question_id: str, value: str
    ) -> AnswerOut:
        session = self._get_session(user_id, session_id)
        if session.status != "active":
            raise ApiError(409, "CONFLICT", "La session est terminée.")
        try:
            qid = uuid.UUID(question_id)
        except ValueError as exc:
            raise ApiError(404, "NOT_FOUND", "Question introuvable.") from exc
        question = self.db.get(OnboardingQuestion, qid)
        if question is None or question.session_id != session.id:
            raise ApiError(404, "NOT_FOUND", "Question introuvable.")

        existing = self.db.get(OnboardingAnswer, question.id)
        if question.status == "answered" and existing is not None:
            if existing.value == value:
                return AnswerOut(
                    session=_session_out(session),
                    question_id=str(question.id),
                    value=value,
                )  # type: ignore[arg-type]
            raise ApiError(
                409,
                "CONFLICT",
                "Une réponse différente existe déjà pour cette question.",
            )

        if question.status != "pending":
            raise ApiError(409, "CONFLICT", "Cette question n’est plus en attente.")

        answer = OnboardingAnswer(question_id=question.id, value=value)
        self.db.add(answer)
        question.status = "answered"
        session.answered_count += 1
        if value in {"like", "dislike"}:
            session.usable_count += 1
            self.ratings.upsert(user_id, question.paper_id, value)
        self.db.commit()
        self.db.refresh(session)
        return AnswerOut(
            session=_session_out(session), question_id=str(question.id), value=value
        )  # type: ignore[arg-type]

    def complete(self, user_id, session_id: str) -> OnboardingSessionOut:
        session = self._get_session(user_id, session_id)
        if session.status == "completed":
            return _session_out(session)
        pending = self._pending_question(session)
        if pending is not None:
            pending.status = "cancelled"
        session.status = "completed"
        session.completed_at = utcnow()
        self._mark_user_completed(user_id)
        self.db.commit()
        self.db.refresh(session)
        return _session_out(session)
