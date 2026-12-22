from uuid import uuid4

import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_password_hashing_and_verification():
    raw = "StrongPassw0rd!2026"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_access_token_roundtrip():
    uid = uuid4()
    token, expires_in = create_access_token(uid, "alice@example.com")
    assert expires_in > 0
    payload = decode_access_token(token)
    assert payload["sub"] == str(uid)
    assert payload["email"] == "alice@example.com"
    assert payload["type"] == "access"


def test_invalid_token_rejected():
    with pytest.raises(jwt.PyJWTError):
        decode_access_token("not.a.valid.token")


def test_refresh_token_digest_is_deterministic():
    raw = generate_refresh_token()
    assert len(raw) >= 40
    assert hash_token(raw) == hash_token(raw)
    assert hash_token(raw) != raw
