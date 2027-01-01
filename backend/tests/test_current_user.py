from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import User


def register_user(client) -> str:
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
    return response.json()["user"]["token"]


@pytest.mark.parametrize("scheme", ["Token", "Bearer"])
def test_get_current_user(client, db_session: Session, scheme: str) -> None:
    token = register_user(client)
    response = client.get("/api/user", headers={"Authorization": f"{scheme} {token}"})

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
    "headers",
    [
        {},
        {"Authorization": "Bearer"},
        {"Authorization": "Basic abc"},
        {"Authorization": "Bearer not-a-jwt"},
    ],
)
def test_get_current_user_rejects_bad_headers(client, headers: dict[str, str]) -> None:
    response = client.get("/api/user", headers=headers)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing credentials"}


def test_get_current_user_rejects_expired_token(client, db_session: Session) -> None:
    register_user(client)
    user = db_session.scalar(select(User).where(User.email == "ada@example.com"))
    assert user is not None

    now = datetime.now(timezone.utc)
    expired_token = jwt.encode(
        {
            "sub": str(user.id),
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(seconds=1),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get(
        "/api/user", headers={"Authorization": f"Bearer {expired_token}"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing credentials"}


def test_get_current_user_rejects_deleted_user(client, db_session: Session) -> None:
    token = register_user(client)
    user = db_session.scalar(select(User).where(User.email == "ada@example.com"))
    assert user is not None

    db_session.delete(user)
    db_session.commit()

    response = client.get("/api/user", headers={"Authorization": f"Token {token}"})
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing credentials"}
