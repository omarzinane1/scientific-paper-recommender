"""Validate concurrent onboarding transactions using PostgreSQL."""

import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.base import Base
from app.main import create_app
from app.models.onboarding import (
    OnboardingAnswer,
    OnboardingQuestion,
    OnboardingSession,
)
from tests.helpers import API, fetch_csrf, register


ONBOARDING = f"{API}/onboarding/sessions"


@pytest.fixture
def postgres_app():
    database_url = os.getenv("TEST_POSTGRES_URL")

    if not database_url:
        pytest.skip("TEST_POSTGRES_URL is not configured")

    url = make_url(database_url)

    if (
        url.get_backend_name() != "postgresql"
        or url.database != "research_concurrency_test"
        or url.host != "postgres-test"
    ):
        pytest.fail("An isolated PostgreSQL test database is required")

    settings = Settings(
        app_env="test",
        database_url=database_url,
        app_origin="http://testserver",
        session_cookie_secure=False,
        recommender_mode="mock",
    )

    application = create_app(settings)

    engine = application.state.engine

    Base.metadata.create_all(engine)

    try:
        yield application
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def authenticated_client(postgres_app):
    with TestClient(postgres_app) as client:
        response = register(
            client,
            fetch_csrf(client),
            email=f"concurrency-{uuid.uuid4().hex}@research.dev",
        )

        assert response.status_code == 201

        headers = {
            "X-CSRF-Token": response.json()["csrf_token"],
        }

        yield client, headers


def concurrent_requests(
    application,
    client,
    headers,
    method,
    path,
    payload=None,
    workers=4,
):
    barrier = Barrier(workers)

    cookies = dict(client.cookies)

    def request():
        with_client = TestClient(application)

        try:
            with_client.cookies.update(cookies)

            barrier.wait(timeout=20)

            return with_client.request(
                method,
                path,
                headers=headers,
                json=payload,
            )

        finally:
            with_client.close()

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(request) for _ in range(workers)]

        return [future.result(timeout=60) for future in futures]


def start_session(client, headers):
    response = client.post(
        ONBOARDING,
        json={"budget": 5},
        headers=headers,
    )

    assert response.status_code == 200

    return response.json()["id"]


def create_question(client, headers, session_id):
    response = client.post(
        f"{ONBOARDING}/{session_id}/next",
        headers=headers,
    )

    assert response.status_code == 200

    question = response.json()["question"]

    assert question is not None

    return question["id"]


def test_concurrent_session_creation(
    postgres_app,
    authenticated_client,
):
    client, headers = authenticated_client

    responses = concurrent_requests(
        postgres_app,
        client,
        headers,
        "POST",
        ONBOARDING,
        {"budget": 5},
    )

    assert all(response.status_code == 200 for response in responses)

    session_ids = {response.json()["id"] for response in responses}

    assert len(session_ids) == 1

    with Session(postgres_app.state.engine) as db:
        count = db.scalar(
            select(func.count())
            .select_from(OnboardingSession)
            .where(OnboardingSession.status == "active")
        )

        assert count == 1


def test_concurrent_next_question(
    postgres_app,
    authenticated_client,
):
    client, headers = authenticated_client

    session_id = start_session(client, headers)

    responses = concurrent_requests(
        postgres_app,
        client,
        headers,
        "POST",
        f"{ONBOARDING}/{session_id}/next",
    )

    assert all(response.status_code == 200 for response in responses)

    question_ids = {response.json()["question"]["id"] for response in responses}

    assert len(question_ids) == 1

    with Session(postgres_app.state.engine) as db:
        session = db.get(
            OnboardingSession,
            uuid.UUID(session_id),
        )

        assert session.asked_count == 1
        assert session.answered_count == 0

        questions = db.scalars(
            select(OnboardingQuestion).where(
                OnboardingQuestion.session_id == session.id
            )
        ).all()

        assert len(questions) == 1
        assert questions[0].status == "pending"


@pytest.mark.parametrize("feedback", ["like", "dislike", "skip"])
def test_concurrent_duplicate_answers(
    postgres_app,
    authenticated_client,
    feedback,
):
    client, headers = authenticated_client

    session_id = start_session(client, headers)

    question_id = create_question(
        client,
        headers,
        session_id,
    )

    responses = concurrent_requests(
        postgres_app,
        client,
        headers,
        "PUT",
        f"{ONBOARDING}/{session_id}/answers/{question_id}",
        {"value": feedback},
    )

    assert all(response.status_code == 200 for response in responses)

    with Session(postgres_app.state.engine) as db:
        session = db.get(
            OnboardingSession,
            uuid.UUID(session_id),
        )

        assert session.asked_count == 1
        assert session.answered_count == 1
        assert session.usable_count == int(feedback != "skip")

        answers = db.scalars(
            select(OnboardingAnswer).where(
                OnboardingAnswer.question_id == uuid.UUID(question_id)
            )
        ).all()

        assert len(answers) == 1
        assert answers[0].value == feedback


def test_concurrent_completion(
    postgres_app,
    authenticated_client,
):
    client, headers = authenticated_client

    session_id = start_session(client, headers)

    question_id = create_question(
        client,
        headers,
        session_id,
    )

    responses = concurrent_requests(
        postgres_app,
        client,
        headers,
        "POST",
        f"{ONBOARDING}/{session_id}/complete",
    )

    assert all(response.status_code == 200 for response in responses)

    assert all(response.json()["status"] == "completed" for response in responses)

    with Session(postgres_app.state.engine) as db:
        session = db.get(
            OnboardingSession,
            uuid.UUID(session_id),
        )

        question = db.get(
            OnboardingQuestion,
            uuid.UUID(question_id),
        )

        assert session.status == "completed"
        assert session.answered_count == 0
        assert question.status == "cancelled"
