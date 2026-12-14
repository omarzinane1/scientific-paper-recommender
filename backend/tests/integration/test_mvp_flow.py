from fastapi.testclient import TestClient

from tests.helpers import API, fetch_csrf, register


def _auth(client: TestClient) -> str:
    csrf = fetch_csrf(client)
    response = register(client, csrf)
    assert response.status_code == 201
    return response.json()["csrf_token"]


def test_catalog_rating_favorite_onboarding_recommendations(client: TestClient) -> None:
    csrf = _auth(client)

    categories = client.get(f"{API}/papers/categories")
    assert categories.status_code == 200
    assert "cs.LG" in categories.json()

    papers = client.get(f"{API}/papers", params={"limit": 5, "sort": "recent"})
    assert papers.status_code == 200
    body = papers.json()
    assert body["total"] >= 20
    paper_id = body["items"][0]["id"]

    detail = client.get(f"{API}/papers/{paper_id}")
    assert detail.status_code == 200
    assert detail.json()["id"] == paper_id

    rated = client.put(
        f"{API}/papers/{paper_id}/rating",
        json={"value": "like"},
        headers={"X-CSRF-Token": csrf},
    )
    assert rated.status_code == 200
    assert rated.json() == {"paper_id": paper_id, "value": "like"}

    favorited = client.put(
        f"{API}/favorites/{paper_id}", headers={"X-CSRF-Token": csrf}
    )
    assert favorited.status_code == 200
    favorites = client.get(f"{API}/favorites")
    assert favorites.status_code == 200
    assert favorites.json()["total"] == 1

    started = client.post(
        f"{API}/onboarding/sessions",
        json={"budget": 2},
        headers={"X-CSRF-Token": csrf},
    )
    assert started.status_code == 200
    session_id = started.json()["id"]

    first = client.post(
        f"{API}/onboarding/sessions/{session_id}/next",
        headers={"X-CSRF-Token": csrf},
    )
    assert first.status_code == 200
    question = first.json()["question"]
    assert question is not None

    answered = client.put(
        f"{API}/onboarding/sessions/{session_id}/answers/{question['id']}",
        json={"value": "like"},
        headers={"X-CSRF-Token": csrf},
    )
    assert answered.status_code == 200
    assert answered.json()["session"]["usable_count"] >= 1

    second = client.post(
        f"{API}/onboarding/sessions/{session_id}/next",
        headers={"X-CSRF-Token": csrf},
    ).json()["question"]
    if second is not None:
        skipped = client.put(
            f"{API}/onboarding/sessions/{session_id}/answers/{second['id']}",
            json={"value": "skip"},
            headers={"X-CSRF-Token": csrf},
        )
        assert skipped.status_code == 200

    completed = client.post(
        f"{API}/onboarding/sessions/{session_id}/complete",
        headers={"X-CSRF-Token": csrf},
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    recs = client.get(f"{API}/recommendations")
    assert recs.status_code == 200
    assert len(recs.json()["items"]) > 0

    profile = client.get(f"{API}/me/profile")
    assert profile.status_code == 200
    assert profile.json()["model_version"] == "mock-v1"

    history = client.get(f"{API}/me/profile/history")
    assert history.status_code == 200
    assert history.json()["total"] >= 1
