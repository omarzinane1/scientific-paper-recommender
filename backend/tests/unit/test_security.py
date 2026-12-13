from app.core.security import (
    hash_password,
    hash_token,
    normalize_email,
    tokens_match,
    verify_password,
)


def test_passwords_are_hashed_with_argon2() -> None:
    password_hash = hash_password("demo-password-123")

    assert password_hash.startswith("$argon2")
    assert password_hash != "demo-password-123"
    assert verify_password("demo-password-123", password_hash)
    assert not verify_password("wrong-password", password_hash)
    assert not verify_password("demo-password-123", "not-a-hash")


def test_email_normalization() -> None:
    assert normalize_email("  Demo@Research.DEV ") == "demo@research.dev"


def test_token_hashing_and_comparison() -> None:
    token = "opaque-session-token"
    stored = hash_token(token)

    assert stored != token
    assert len(stored) == 64
    assert tokens_match(token, stored)
    assert not tokens_match("other-token", stored)
