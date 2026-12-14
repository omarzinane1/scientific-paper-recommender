from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.security import hash_token
from app.models.auth_session import AuthSession
from app.models.user import User
from app.utils.time import utcnow
from tests.helpers import API, fetch_csrf, login, register


def test_csrf_endpoint_sets_pre_auth_cookie(client: TestClient) -> None:
    response = client.get(f"{API}/auth/csrf")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"csrf_token"}
    assert body["csrf_token"]
    cookie = response.headers["set-cookie"]
    assert "spr_csrf=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Path=/" in cookie


def test_register_requires_csrf(client: TestClient) -> None:
    response = client.post(
        f"{API}/auth/register",
        json={
            "display_name": "Demo User",
            "email": "demo@research.dev",
            "password": "demo-password-123",
        },
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_INVALID"


def test_register_returns_user_and_session_cookie(
    client: TestClient, csrf: str
) -> None:
    response = register(client, csrf)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"user", "csrf_token"}
    assert body["user"] == {
        "id": body["user"]["id"],
        "email": "demo@research.dev",
        "display_name": "Demo User",
        "role": "user",
        "onboarding_completed": False,
    }
    assert body["csrf_token"]
    assert "password" not in response.text
    assert "$argon2" not in response.text

    cookie = response.headers["set-cookie"]
    assert "spr_session=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "Path=/" in cookie

    me = client.get(f"{API}/me")
    assert me.status_code == 200
    assert me.json()["email"] == "demo@research.dev"


def test_me_requires_a_session(client: TestClient) -> None:
    response = client.get(f"{API}/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


def test_register_reports_every_invalid_field(client: TestClient, csrf: str) -> None:
    response = register(
        client,
        csrf,
        display_name="A",
        email="bad",
        password="short",
    )

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["fields"] == {
        "display_name": "Indiquez au moins 2 caractères.",
        "email": "Format d’email invalide.",
        "password": "Le mot de passe doit contenir au moins 12 caractères.",
    }


def test_duplicate_email_is_rejected(client: TestClient, csrf: str) -> None:
    assert register(client, csrf, email="Demo@Research.dev").status_code == 201
    client.cookies.clear()
    second_csrf = fetch_csrf(client)

    response = register(client, second_csrf, email="demo@research.dev")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_TAKEN"


def test_login_rejects_bad_credentials_and_rotates_sessions(
    client: TestClient, csrf: str
) -> None:
    created = register(client, csrf)
    assert created.status_code == 201
    old_session = client.cookies.get("spr_session")
    assert old_session

    helper = TestClient(client.app)
    new_csrf = fetch_csrf(helper)
    pre_auth_cookie = helper.cookies.get("spr_csrf")
    assert pre_auth_cookie
    client.cookies.set("spr_csrf", pre_auth_cookie)

    bad = login(client, new_csrf, password="wrong-password-123")
    assert bad.status_code == 401
    assert bad.json()["error"]["message"] == "Email ou mot de passe incorrect."

    good = login(client, new_csrf)
    assert good.status_code == 200
    assert good.json()["user"]["email"] == "demo@research.dev"
    assert client.cookies.get("spr_session") != old_session

    stale = TestClient(client.app)
    stale.cookies.set("spr_session", old_session)
    assert stale.get(f"{API}/me").status_code == 401


def test_login_requires_csrf_and_valid_origin(client: TestClient, csrf: str) -> None:
    assert register(client, csrf).status_code == 201
    client.cookies.clear()
    fresh_csrf = fetch_csrf(client)

    no_csrf = client.post(
        f"{API}/auth/login",
        json={"email": "demo@research.dev", "password": "demo-password-123"},
    )
    assert no_csrf.status_code == 403

    blocked = client.post(
        f"{API}/auth/login",
        json={"email": "demo@research.dev", "password": "demo-password-123"},
        headers={
            "X-CSRF-Token": fresh_csrf,
            "Origin": "http://evil.example",
        },
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "CSRF_INVALID"

    allowed = client.post(
        f"{API}/auth/login",
        json={"email": "demo@research.dev", "password": "demo-password-123"},
        headers={
            "X-CSRF-Token": fresh_csrf,
            "Origin": "http://testserver",
        },
    )
    assert allowed.status_code == 200


def test_logout_revokes_the_session(client: TestClient, csrf: str) -> None:
    assert register(client, csrf).status_code == 201
    session_csrf = fetch_csrf(client)

    without_csrf = client.post(f"{API}/auth/logout")
    assert without_csrf.status_code == 403

    response = client.post(f"{API}/auth/logout", headers={"X-CSRF-Token": session_csrf})
    assert response.status_code == 204
    assert client.get(f"{API}/me").status_code == 401


def test_patch_me_updates_display_name(client: TestClient, csrf: str) -> None:
    assert register(client, csrf).status_code == 201
    session_csrf = fetch_csrf(client)

    assert (
        client.patch(f"{API}/me", json={"display_name": "Camille Martin"}).status_code
        == 403
    )
    response = client.patch(
        f"{API}/me",
        json={"display_name": "Camille Martin"},
        headers={"X-CSRF-Token": session_csrf},
    )
    assert response.status_code == 200
    assert response.json()["display_name"] == "Camille Martin"


def test_delete_account_requires_password_and_csrf(
    client: TestClient, csrf: str
) -> None:
    assert register(client, csrf).status_code == 201
    session_csrf = fetch_csrf(client)

    wrong = client.request(
        "DELETE",
        f"{API}/me",
        json={"password": "not-the-password"},
        headers={"X-CSRF-Token": session_csrf},
    )
    assert wrong.status_code == 403
    assert wrong.json()["error"]["code"] == "INVALID_PASSWORD"

    response = client.request(
        "DELETE",
        f"{API}/me",
        json={"password": "demo-password-123"},
        headers={"X-CSRF-Token": session_csrf},
    )
    assert response.status_code == 204
    assert client.get(f"{API}/me").status_code == 401

    with client.app.state.session_factory() as db:
        assert db.scalar(select(User)) is None
        assert db.scalar(select(AuthSession)) is None


def test_expired_session_is_rejected(client: TestClient, csrf: str) -> None:
    assert register(client, csrf).status_code == 201
    token = client.cookies.get("spr_session")
    assert token

    with client.app.state.session_factory() as db:
        db.execute(
            update(AuthSession)
            .where(AuthSession.token_hash == hash_token(token))
            .values(expires_at=utcnow() - timedelta(minutes=1))
        )
        db.commit()

    assert client.get(f"{API}/me").status_code == 401


def test_idle_session_is_rejected(client: TestClient, csrf: str) -> None:
    assert register(client, csrf).status_code == 201
    token = client.cookies.get("spr_session")
    assert token

    with client.app.state.session_factory() as db:
        db.execute(
            update(AuthSession)
            .where(AuthSession.token_hash == hash_token(token))
            .values(last_seen_at=utcnow() - timedelta(hours=1))
        )
        db.commit()

    assert client.get(f"{API}/me").status_code == 401


def test_admin_role_comes_from_server_configuration(
    client: TestClient, csrf: str
) -> None:
    response = register(client, csrf, email="admin@research.dev")

    assert response.status_code == 201
    assert response.json()["user"]["role"] == "admin"


def test_error_envelope_and_request_id(client: TestClient) -> None:
    response = client.get(f"{API}/me", headers={"X-Request-ID": "req-contract-test"})

    assert response.status_code == 401
    assert response.headers["X-Request-ID"] == "req-contract-test"
    assert response.json()["error"]["request_id"] == "req-contract-test"


def test_health_readiness(client: TestClient) -> None:
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_production_cookie_is_host_prefixed_and_secure(settings) -> None:
    production = settings.model_copy(
        update={
            "app_env": "production",
            "session_cookie_secure": None,
            "database_url": "sqlite+pysqlite:///:memory:",
        }
    )
    from app.db.base import Base
    from app.main import create_app

    application = create_app(production)
    Base.metadata.create_all(application.state.engine)
    with TestClient(application, base_url="https://testserver") as production_client:
        token = fetch_csrf(production_client)
        response = register(production_client, token)

    assert response.status_code == 201
    cookie = response.headers["set-cookie"]
    assert "__Host-session=" in cookie
    assert "Secure" in cookie
    assert "Path=/" in cookie
    assert "Domain=" not in cookie
