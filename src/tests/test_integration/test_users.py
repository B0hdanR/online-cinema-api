from datetime import datetime, timezone, timedelta
from src.core.datetime import ensure_utc, utc_now

import pytest
from sqlalchemy import select

from src.core.config import settings
from src.modules.users.models import (
    UserModel,
    ActivationTokenModel,
    RefreshTokenModel,
)
from src.security.jwt import jwt_manager


@pytest.mark.asyncio
async def test_register_user_success(client, db_session, seed_user_groups, email_service_stub):
    """
    Test successful user registration.

    A valid registration creates a user, an activation token, and sends an email.
    """

    payload = {
        "email": "testuser@example.com",
        "password": "Testuser12345testuser!",
    }

    response = await client.post("/users/register/", json=payload)
    assert response.status_code == 201, response.text

    response_data = response.json()
    assert response_data["email"] == payload["email"]
    assert "id" in response_data

    stmt = select(UserModel).where(UserModel.email == payload["email"])
    result = await db_session.execute(stmt)
    created_user = result.scalars().first()
    assert created_user is not None
    assert created_user.email == payload["email"]
    assert created_user.is_active is False

    stmt_token = select(ActivationTokenModel).where(ActivationTokenModel.user_id == created_user.id)
    result = await db_session.execute(stmt_token)
    activation_token = result.scalars().first()
    assert activation_token is not None
    assert activation_token.user_id == created_user.id
    assert activation_token.token is not None
    assert ensure_utc(activation_token.expires_at) > utc_now()

    # the email was "sent" via the stub, not over real SMTP
    assert len(email_service_stub.sent_activation_emails) == 1
    sent = email_service_stub.sent_activation_emails[0]
    assert sent["to_email"] == payload["email"]
    assert sent["activation_token"] == activation_token.token


@pytest.mark.asyncio
async def test_register_user_duplicate_email(client, db_session, seed_user_groups):
    """Registering twice with the same email returns 409 Conflict."""

    payload = {
        "email": "duplicate@example.com",
        "password": "Duplicate12345duplicate!",
    }

    first = await client.post("/users/register/", json=payload)
    assert first.status_code == 201

    stmt = select(UserModel).where(UserModel.email == payload["email"])
    result = await db_session.execute(stmt)
    created_user = result.scalars().first()
    assert created_user is not None

    second = await client.post("/users/register/", json=payload)
    assert second.status_code == 409
    assert second.json()["detail"] == f"A user with this email {payload['email']} already exists."


@pytest.mark.asyncio
async def test_register_user_no_default_group(client):
    """If the USER group hasn't been seeded, registration fails with 500."""

    payload = {
        "email": "nogroup@example.com",
        "password": "Nogroup12345nogroup!",
    }

    response = await client.post("/users/register/", json=payload)
    assert response.status_code == 500
    assert response.json()["detail"] == "Default user group not found."


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "invalid_password, expected_error",
    [
        ("Sh0rt!", "Password must contain at least 8 characters."),
        ("nouppercase1!", "Password must contain at least one uppercase letter."),
        ("NOLOWERCASE1!", "Password must contain at least one lowercase letter."),
        ("NoDigitHere!", "Password must contain at least one digit."),
        ("NoSpecialChar1", "Password must contain at least one special character: @, $, !, %, *, ?, #, &."),
    ],
)
async def test_register_user_weak_password(client, seed_user_groups, invalid_password, expected_error):
    """Each password rule is validated in order; the first violation wins."""

    payload = {
        "email": "weakpass@example.com",
        "password": invalid_password,
    }

    response = await client.post("/users/register/", json=payload)
    assert response.status_code == 422, response.text
    assert expected_error in str(response.json())


@pytest.mark.asyncio
async def test_activate_user_success(client, db_session, seed_user_groups):
    """A valid, unexpired token activates the account and is deleted afterward."""

    registration_payload = {
        "email": "activate@example.com",
        "password": "Activate12345activate!",
    }
    reg_response = await client.post("/users/register/", json=registration_payload)
    assert reg_response.status_code == 201

    stmt = select(UserModel).where(UserModel.email == registration_payload["email"])
    user = (await db_session.execute(stmt)).scalars().first()
    assert user is not None
    assert not user.is_active

    stmt_token = select(ActivationTokenModel).where(ActivationTokenModel.user_id == user.id)
    activation_token = (await db_session.execute(stmt_token)).scalars().first()

    response = await client.post(
        "/users/activate/", json={"token": activation_token.token}
    )
    assert response.status_code == 200
    assert response.json()["message"] == "User account activated successfully."

    await db_session.refresh(user)
    assert user.is_active is True

    stmt = select(ActivationTokenModel).where(ActivationTokenModel.user_id == user.id)
    remaining_token = (await db_session.execute(stmt)).scalars().first()
    assert remaining_token is None


@pytest.mark.asyncio
async def test_activate_user_by_link_get(client, db_session, seed_user_groups):
    """The GET /users/activate/?token=... variant (used by the email link) also works."""

    registration_payload = {
        "email": "linkactivate@example.com",
        "password": "Linkactivate12345linkactivate!",
    }
    await client.post("/users/register/", json=registration_payload)

    stmt = select(UserModel).where(UserModel.email == registration_payload["email"])
    user = (await db_session.execute(stmt)).scalars().first()
    stmt_token = select(ActivationTokenModel).where(ActivationTokenModel.user_id == user.id)
    activation_token = (await db_session.execute(stmt_token)).scalars().first()

    response = await client.get(f"/users/activate/?token={activation_token.token}")
    assert response.status_code == 200
    assert response.json()["message"] == "User account activated successfully."


@pytest.mark.asyncio
async def test_activate_user_invalid_token(client):
    """An unknown token returns 400."""

    response = await client.post("/users/activate/", json={"token": "does-not-exist"})
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid or expired activation token."


@pytest.mark.asyncio
async def test_activate_user_expired_token(client, db_session, seed_user_groups):
    """An expired token is rejected and removed from the database."""

    registration_payload = {
        "email": "expiredtoken@example.com",
        "password": "Expiredtoken12345expiredtoken!",
    }
    await client.post("/users/register/", json=registration_payload)

    stmt = select(UserModel).where(UserModel.email == registration_payload["email"])
    user = (await db_session.execute(stmt)).scalars().first()
    assert user is not None
    assert not user.is_active

    stmt_token = select(ActivationTokenModel).where(ActivationTokenModel.user_id == user.id)
    activation_token = (await db_session.execute(stmt_token)).scalars().first()
    assert activation_token is not None

    activation_token.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    await db_session.commit()

    response = await client.post(
        "/users/activate/", json={"token": activation_token.token}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid or expired activation token."

    stmt_token = select(ActivationTokenModel).where(ActivationTokenModel.user_id == user.id)
    remaining_token = (await db_session.execute(stmt_token)).scalars().first()
    assert remaining_token is None


@pytest.mark.asyncio
async def test_activate_already_active_user(client, db_session, active_user):
    """Activating an already-active account returns 400."""

    activation_token = ActivationTokenModel(user_id=active_user.id)
    db_session.add(activation_token)
    await db_session.commit()
    await db_session.refresh(activation_token)

    response = await client.post(
        "/users/activate/", json={"token": activation_token.token}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "User account is already activated."


@pytest.mark.asyncio
async def test_login_user_success(client, db_session, active_user):
    """A correct email/password pair returns an access and refresh token."""

    response = await client.post(
        "/users/login/",
        json={"email": active_user.email, "password": "Active12345active!"},
    )
    assert response.status_code == 200

    data = response.json()
    assert data["access_token"]
    assert data["refresh_token"]

    payload = jwt_manager.decode_access_token(data["access_token"])
    assert payload["sub"] == str(active_user.id)

    stmt_refresh = select(RefreshTokenModel).where(RefreshTokenModel.user_id == active_user.id)
    stored = (await db_session.execute(stmt_refresh)).scalars().first()
    assert stored is not None
    assert stored.token == data["refresh_token"]


@pytest.mark.asyncio
async def test_login_user_wrong_password(client, active_user):
    response = await client.post(
        "/users/login/",
        json={"email": active_user.email, "password": "WrongPassword12345!"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


@pytest.mark.asyncio
async def test_login_user_unknown_email(client, seed_user_groups):
    response = await client.post(
        "/users/login/",
        json={
            "email": "nobody@example.com",
            "password": "Nobody12345nobody!",
        },
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


@pytest.mark.asyncio
async def test_login_user_inactive_account(client, db_session, seed_user_groups):
    """A registered but not activated user cannot log in."""

    registration_payload = {
        "email": "notactivated@example.com",
        "password": "Notactivated12345!",
    }
    await client.post("/users/register/", json=registration_payload)

    response = await client.post("/users/login/", json=registration_payload)
    assert response.status_code == 403
    assert response.json()["detail"] == "User account is not activated."


@pytest.mark.asyncio
async def test_refresh_access_token_success(client, active_user):
    """Test successful access token refresh."""
    login_response = await client.post(
        "/users/login/",
        json={"email": active_user.email, "password": "Active12345active!"},
    )
    refresh_token = login_response.json()["refresh_token"]

    response = await client.post("/users/refresh/", json={"refresh_token": refresh_token})
    assert response.status_code == 200

    data = response.json()
    assert "access_token" in data
    assert data["access_token"]

    new_access_token = response.json()["access_token"]
    payload = jwt_manager.decode_access_token(new_access_token)
    assert payload["sub"] == str(active_user.id)


@pytest.mark.asyncio
async def test_refresh_access_token_expired_jwt(client):
    """A refresh token with expired token is rejected."""

    expired_token = jwt_manager._create_token(
        subject="1",
        token_type="refresh",
        secret_key=settings.JWT_REFRESH_SECRET_KEY,
        expires_delta=timedelta(days=-1),
    )

    response = await client.post("/users/refresh/", json={"refresh_token": expired_token})
    assert response.status_code == 401
    assert response.json()["detail"] == "Token has expired."


@pytest.mark.asyncio
async def test_refresh_access_token_not_in_database(client):
    """A structurally valid, unexpired JWT that was never stored is rejected."""

    token = jwt_manager.create_refresh_token(subject="1")

    response = await client.post("/users/refresh/", json={"refresh_token": token})
    assert response.status_code == 401
    assert response.json()["detail"] == "Refresh token not found."


@pytest.mark.asyncio
async def test_refresh_access_token_inactive_user(client, db_session, seed_user_groups):
    """If the user was deactivated after issuing the refresh token, refresh fails."""

    registration_payload = {
        "email": "inactive@example.com",
        "password": "Inactive12345inactive!",
    }
    await client.post("/users/register/", json=registration_payload)

    stmt = select(UserModel).where(UserModel.email == registration_payload["email"])
    user = (await db_session.execute(stmt)).scalars().first()

    token = jwt_manager.create_refresh_token(subject=str(user.id))
    refresh_token = RefreshTokenModel(user_id=user.id, token=token)
    db_session.add(refresh_token)
    await db_session.commit()

    response = await client.post("/users/refresh/", json={"refresh_token": token})
    assert response.status_code == 403
    assert response.json()["detail"] == "User account is not activated."
