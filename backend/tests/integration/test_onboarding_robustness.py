"""Validate onboarding edge cases and user isolation."""

import pytest
from fastapi.testclient import TestClient

from tests.helpers import API, fetch_csrf, register


ONBOARDING = f"{API}/onboarding/sessions"


def authenticate(client, email="robustness@research.dev"):
    response = register(
        client,
        fetch_csrf(client),
        email=email,
    )

    assert response.status_code == 201

    return {
        "X-CSRF-Token": response.json()["csrf_token"],
    }


def start(client, headers, budget=5):
    response = client.post(
        ONBOARDING,
        json={"budget": budget},
        headers=headers,
    )

    assert response.status_code == 200, response.text

    return response.json()


def next_question(client, headers, session_id):
    response = client.post(
        f"{ONBOARDING}/{session_id}/next",
        headers=headers,
    )

    assert response.status_code == 200, response.text

    return response.json()


def answer(client, headers, session_id, question_id, value):
    return client.put(
        f"{ONBOARDING}/{session_id}/answers/{question_id}",
        json={"value": value},
        headers=headers,
    )


def complete(client, headers, session_id):
    response = client.post(
        f"{ONBOARDING}/{session_id}/complete",
        headers=headers,
    )

    assert response.status_code == 200, response.text

    return response.json()


def assert_recommendations(client, excluded=None):
    response = client.get(f"{API}/recommendations")

    assert response.status_code == 200

    items = response.json()["items"]

    assert len(items) == 10

    ids = [item["paper"]["id"] for item in items]
    scores = [item["score"] for item in items]

    assert len(ids) == len(set(ids))
    assert all(0 <= score <= 1 for score in scores)
    assert scores == sorted(scores, reverse=True)

    if excluded:
        assert not (set(ids) & set(excluded))

    return items


def test_zero_budget(client):
    headers = authenticate(client)

    session = start(client, headers, budget=0)

    assert session["status"] == "completed"
    assert session["asked_count"] == 0
    assert session["answered_count"] == 0
    assert session["usable_count"] == 0

    result = next_question(client, headers, session["id"])

    assert result["question"] is None

    me = client.get(f"{API}/me")

    assert me.status_code == 200
    assert me.json()["onboarding_completed"] is True

    assert_recommendations(client)


@pytest.mark.parametrize("budget", [-1, 21])
def test_invalid_budget(client, budget):
    headers = authenticate(client)

    response = client.post(
        ONBOARDING,
        json={"budget": budget},
        headers=headers,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "feedback,expected_usable",
    [
        ("skip", 0),
        ("like", 3),
        ("dislike", 3),
    ],
)
def test_uniform_feedback(client, feedback, expected_usable):
    headers = authenticate(client)

    session = start(client, headers, budget=3)

    session_id = session["id"]
    asked = set()

    for position in range(1, 4):
        result = next_question(client, headers, session_id)

        question = result["question"]

        assert question is not None
        assert question["position"] == position

        paper_id = question["paper"]["id"]

        assert paper_id not in asked

        asked.add(paper_id)

        response = answer(
            client,
            headers,
            session_id,
            question["id"],
            feedback,
        )

        assert response.status_code == 200

        body = response.json()

        assert body["value"] == feedback
        assert body["session"]["answered_count"] == position

        detail = client.get(f"{API}/papers/{paper_id}")

        assert detail.status_code == 200

        expected_rating = None if feedback == "skip" else feedback

        assert detail.json()["my_rating"] == expected_rating

    exhausted = next_question(client, headers, session_id)

    assert exhausted["question"] is None

    completed = complete(client, headers, session_id)

    assert completed["status"] == "completed"
    assert completed["asked_count"] == 3
    assert completed["answered_count"] == 3
    assert completed["usable_count"] == expected_usable

    assert_recommendations(client, excluded=asked)


def test_start_is_idempotent(client):
    headers = authenticate(client)

    first = start(client, headers, budget=5)
    second = start(client, headers, budget=3)

    assert first["id"] == second["id"]
    assert second["budget"] == 5


def test_pending_question_is_idempotent(client):
    headers = authenticate(client)

    session = start(client, headers)
    session_id = session["id"]

    first = next_question(client, headers, session_id)
    second = next_question(client, headers, session_id)

    assert first["question"]["id"] == second["question"]["id"]
    assert first["question"]["paper"]["id"] == second["question"]["paper"]["id"]

    assert second["session"]["asked_count"] == 1
    assert second["session"]["answered_count"] == 0


@pytest.mark.parametrize("feedback", ["like", "dislike", "skip"])
def test_answer_is_idempotent(client, feedback):
    headers = authenticate(client)

    session = start(client, headers)
    session_id = session["id"]

    question = next_question(
        client,
        headers,
        session_id,
    )["question"]

    for _ in range(2):
        response = answer(
            client,
            headers,
            session_id,
            question["id"],
            feedback,
        )

        assert response.status_code == 200

        body = response.json()["session"]

        assert body["answered_count"] == 1
        assert body["usable_count"] == int(feedback != "skip")


def test_conflicting_answer_is_rejected(client):
    headers = authenticate(client)

    session = start(client, headers)
    session_id = session["id"]

    question = next_question(
        client,
        headers,
        session_id,
    )["question"]

    first = answer(
        client,
        headers,
        session_id,
        question["id"],
        "like",
    )

    assert first.status_code == 200

    conflicting = answer(
        client,
        headers,
        session_id,
        question["id"],
        "dislike",
    )

    assert conflicting.status_code == 409

    current = client.get(f"{ONBOARDING}/active").json()

    assert current["answered_count"] == 1
    assert current["usable_count"] == 1


def test_invalid_feedback(client):
    headers = authenticate(client)

    session = start(client, headers)
    session_id = session["id"]

    question = next_question(
        client,
        headers,
        session_id,
    )["question"]

    response = answer(
        client,
        headers,
        session_id,
        question["id"],
        "unknown",
    )

    assert response.status_code == 422


def test_resume_existing_session(client):
    headers = authenticate(client)

    session = start(client, headers, budget=3)
    session_id = session["id"]

    first = next_question(
        client,
        headers,
        session_id,
    )["question"]

    response = answer(
        client,
        headers,
        session_id,
        first["id"],
        "like",
    )

    assert response.status_code == 200

    pending = next_question(
        client,
        headers,
        session_id,
    )["question"]

    resumed = client.get(f"{ONBOARDING}/active")

    assert resumed.status_code == 200

    body = resumed.json()

    assert body["id"] == session_id
    assert body["asked_count"] == 2
    assert body["answered_count"] == 1

    retried = next_question(
        client,
        headers,
        session_id,
    )["question"]

    assert retried["id"] == pending["id"]


def test_early_completion_with_pending_question(client):
    headers = authenticate(client)

    session = start(client, headers)
    session_id = session["id"]

    pending = next_question(
        client,
        headers,
        session_id,
    )["question"]

    completed = complete(client, headers, session_id)

    assert completed["status"] == "completed"
    assert completed["asked_count"] == 1
    assert completed["answered_count"] == 0
    assert completed["usable_count"] == 0

    repeated = complete(client, headers, session_id)

    assert repeated == completed

    result = next_question(client, headers, session_id)

    assert result["question"] is None

    late_answer = answer(
        client,
        headers,
        session_id,
        pending["id"],
        "like",
    )

    assert late_answer.status_code == 409

    assert_recommendations(
        client,
        excluded={pending["paper"]["id"]},
    )


def test_cross_user_session_access_is_rejected(client, app):
    owner_headers = authenticate(
        client,
        email="owner@research.dev",
    )

    session = start(client, owner_headers)
    session_id = session["id"]

    question = next_question(
        client,
        owner_headers,
        session_id,
    )["question"]

    other = TestClient(app)

    try:
        other_headers = authenticate(
            other,
            email="other@research.dev",
        )

        response = other.post(
            f"{ONBOARDING}/{session_id}/next",
            headers=other_headers,
        )

        assert response.status_code == 404

        response = answer(
            other,
            other_headers,
            session_id,
            question["id"],
            "like",
        )

        assert response.status_code == 404

        response = other.post(
            f"{ONBOARDING}/{session_id}/complete",
            headers=other_headers,
        )

        assert response.status_code == 404

        current = client.get(f"{ONBOARDING}/active").json()

        assert current["status"] == "active"
        assert current["answered_count"] == 0

    finally:
        other.close()


def test_unknown_session(client):
    headers = authenticate(client)

    response = client.post(
        f"{ONBOARDING}/invalid-session/next",
        headers=headers,
    )

    assert response.status_code == 404
