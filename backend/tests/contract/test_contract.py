from fastapi.testclient import TestClient

from tests.helpers import API, fetch_csrf


def test_error_contract_is_stable(client: TestClient) -> None:
    response = client.get(f"{API}/me")

    assert response.status_code == 401
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "request_id"}
    assert isinstance(body["error"]["request_id"], str)


def test_validation_error_contract(client: TestClient) -> None:
    token = fetch_csrf(client)
    response = client.post(
        f"{API}/auth/register",
        json={"display_name": "", "email": "", "password": ""},
        headers={"X-CSRF-Token": token},
    )

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert set(error["fields"]) == {"display_name", "email", "password"}


def test_openapi_documents_the_auth_surface(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()

    paths = schema["paths"]
    for path in (
        f"{API}/auth/csrf",
        f"{API}/auth/register",
        f"{API}/auth/login",
        f"{API}/auth/logout",
        f"{API}/me",
    ):
        assert path in paths
