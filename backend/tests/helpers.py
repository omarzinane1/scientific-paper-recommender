from fastapi.testclient import TestClient

API = "/api/v1"


def fetch_csrf(client: TestClient) -> str:
    response = client.get(f"{API}/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]


def register(
    client: TestClient,
    csrf_token: str,
    *,
    display_name: str = "Demo User",
    email: str = "demo@research.dev",
    password: str = "demo-password-123",
):
    return client.post(
        f"{API}/auth/register",
        json={
            "display_name": display_name,
            "email": email,
            "password": password,
        },
        headers={"X-CSRF-Token": csrf_token},
    )


def login(
    client: TestClient,
    csrf_token: str,
    *,
    email: str = "demo@research.dev",
    password: str = "demo-password-123",
):
    return client.post(
        f"{API}/auth/login",
        json={"email": email, "password": password},
        headers={"X-CSRF-Token": csrf_token},
    )
