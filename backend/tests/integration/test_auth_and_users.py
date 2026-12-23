import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert "status" in body
    assert "database" in body
    assert "redis" in body


@pytest.mark.asyncio
async def test_register_login_me_and_duplicate_email(client: AsyncClient):
    reg_payload = {
        "email": "Alice@Example.com",
        "password": "SecurePassword123!",
        "display_name": "Alice",
        "timezone": "Asia/Kolkata",
        "preferred_currency": "INR",
    }
    resp = await client.post("/api/v1/auth/register", json=reg_payload)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["preferred_currency"] == "INR"
    assert data["access_token"]
    assert data["refresh_token"]

    # Duplicate email returns 409
    dup = await client.post("/api/v1/auth/register", json=reg_payload)
    assert dup.status_code == 409

    # /auth/me requires valid bearer token
    unauth = await client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["display_name"] == "Alice"
    assert me.json()["preferences"]["privacy_preferences"]["redact_pii_before_llm"] is True

    # Login with valid and invalid password
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    good_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "SecurePassword123!"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["access_token"]


@pytest.mark.asyncio
async def test_refresh_token_rotation_and_reuse_detection(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "bob@example.com",
            "password": "SecurePassword123!",
            "display_name": "Bob",
        },
    )
    assert reg.status_code == 201
    token_1 = reg.json()["refresh_token"]

    # Rotate token_1 -> token_2
    rot = await client.post("/api/v1/auth/refresh", json={"refresh_token": token_1})
    assert rot.status_code == 200
    token_2 = rot.json()["refresh_token"]
    assert token_2 != token_1

    # Replaying revoked token_1 must fail AND revoke the entire family (token_2)
    replay = await client.post("/api/v1/auth/refresh", json={"refresh_token": token_1})
    assert replay.status_code == 401

    compromised = await client.post("/api/v1/auth/refresh", json={"refresh_token": token_2})
    assert compromised.status_code == 401


@pytest.mark.asyncio
async def test_profile_preferences_export_and_account_deletion(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "carol@example.com",
            "password": "SecurePassword123!",
            "display_name": "Carol",
        },
    )
    access = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {access}"}

    patch_profile = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"display_name": "Carol Vance", "preferred_currency": "EUR"},
    )
    assert patch_profile.status_code == 200
    assert patch_profile.json()["display_name"] == "Carol Vance"
    assert patch_profile.json()["preferred_currency"] == "EUR"

    patch_prefs = await client.patch(
        "/api/v1/users/me/preferences",
        headers=headers,
        json={"privacy_preferences": {"allow_llm_document_processing": True}},
    )
    assert patch_prefs.status_code == 200
    assert patch_prefs.json()["privacy_preferences"]["allow_llm_document_processing"] is True

    export_resp = await client.get("/api/v1/users/me/export", headers=headers)
    assert export_resp.status_code == 200
    assert export_resp.json()["user"]["email"] == "carol@example.com"

    delete_resp = await client.delete("/api/v1/users/me", headers=headers)
    assert delete_resp.status_code == 204

    after_delete = await client.get("/api/v1/auth/me", headers=headers)
    assert after_delete.status_code == 401


@pytest.mark.asyncio
async def test_forgot_password_otp_reset_and_session_revocation(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "otpuser@example.com",
            "password": "OldPassword123!",
            "display_name": "OtpUser",
        },
    )
    assert reg.status_code == 201
    old_refresh = reg.json()["refresh_token"]

    # Request OTP (non-production without SMTP returns dev_otp)
    req = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "otpuser@example.com"},
    )
    assert req.status_code == 200
    otp = req.json()["dev_otp"]
    assert len(otp) == 6

    # Wrong OTP fails
    bad = await client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "otpuser@example.com",
            "otp": "000000" if otp != "000000" else "999999",
            "new_password": "NewPassword123!",
        },
    )
    assert bad.status_code == 401

    # Correct OTP succeeds
    ok = await client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "otpuser@example.com",
            "otp": otp,
            "new_password": "NewPassword123!",
        },
    )
    assert ok.status_code == 204

    # Old refresh token is revoked after password reset
    revoked = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert revoked.status_code == 401

    # Old password fails, new password succeeds
    old_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "otpuser@example.com", "password": "OldPassword123!"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "otpuser@example.com", "password": "NewPassword123!"},
    )
    assert new_login.status_code == 200
