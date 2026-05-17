import pytest
from httpx import AsyncClient

from app.core.security import create_access_token, decode_access_token

pytestmark = pytest.mark.asyncio


async def test_register_success(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "test@example.com", "password": "securepassword"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert "id" in data
    assert "hashed_password" not in data


async def test_register_duplicate_email(client: AsyncClient):
    payload = {"email": "dup@example.com", "password": "securepassword"}
    await client.post("/api/v1/auth/register", json=payload)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409


async def test_register_weak_password(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "password": "short"},
    )
    assert response.status_code == 422


async def test_login_success(client: AsyncClient):
    creds = {"email": "login_test@example.com", "password": "securepassword"}
    await client.post("/api/v1/auth/register", json=creds)

    response = await client.post("/api/v1/auth/login", json=creds)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient):
    creds = {"email": "badpass@example.com", "password": "correctpassword"}
    await client.post("/api/v1/auth/register", json=creds)

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "badpass@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


async def test_login_nonexistent_user(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "ghost@example.com", "password": "password"},
    )
    assert response.status_code == 401


async def test_get_me_authenticated(client: AsyncClient):
    creds = {"email": "me@example.com", "password": "securepassword"}
    await client.post("/api/v1/auth/register", json=creds)
    login = await client.post("/api/v1/auth/login", json=creds)
    token = login.json()["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


async def test_get_me_unauthenticated(client: AsyncClient):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_jwt_round_trip():
    token = create_access_token(subject=42)
    payload = decode_access_token(token)
    assert payload["sub"] == "42"


def test_jwt_invalid_token():
    from jose import JWTError

    with pytest.raises(JWTError):
        decode_access_token("this.is.not.valid")
