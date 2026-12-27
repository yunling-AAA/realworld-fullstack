import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import User


def register_user(client) -> None:
    response = client.post(
        "/api/users",
        json={
            "user": {
                "username": "ada",
                "email": "ada@example.com",
                "password": "password123",
            }
        },
    )
    assert response.status_code == 201


def test_login_success(client, db_session: Session) -> None:
    register_user(client)
    response = client.post(
        "/api/users/login",
        json={"user": {"email": "ADA@Example.COM", "password": "password123"}},
    )

    assert response.status_code == 200
    user_data = response.json()["user"]
    assert set(user_data) == {"email", "token", "username", "bio", "image"}
    assert user_data["email"] == "ada@example.com"
    assert user_data["username"] == "ada"

    stored = db_session.scalar(select(User).where(User.email == "ada@example.com"))
    assert stored is not None
    claims = jwt.decode(
        user_data["token"], settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
    )
    assert claims["sub"] == str(stored.id)


@pytest.mark.parametrize(
    "credentials",
    [
        {"email": "ada@example.com", "password": "wrong-password"},
        {"email": "nobody@example.com", "password": "password123"},
    ],
)
def test_login_rejects_invalid_credentials(client, credentials: dict[str, str]) -> None:
    register_user(client)
    response = client.post("/api/users/login", json={"user": credentials})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "user_data",
    [
        {"email": "not-an-email", "password": "password123"},
        {"email": "ada@example.com", "password": ""},
        {"email": "ada@example.com"},
    ],
)
def test_login_validates_input(client, user_data: dict[str, str]) -> None:
    response = client.post("/api/users/login", json={"user": user_data})
    assert response.status_code == 422
