import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import User
from app.security import verify_password


def registration_payload(**overrides: str) -> dict:
    user = {"username": "ada", "email": "ada@example.com", "password": "password123"}
    user.update(overrides)
    return {"user": user}


def test_register_user(client, db_session: Session) -> None:
    response = client.post(
        "/api/users",
        json=registration_payload(username="  ada  ", email="Ada@Example.COM"),
    )
    assert response.status_code == 201
    body = response.json()
    user_data = body["user"]
    assert set(user_data) == {"email", "token", "username", "bio", "image"}
    assert user_data["username"] == "ada"
    assert user_data["email"] == "ada@example.com"

    stored = db_session.scalar(select(User).where(User.email == "ada@example.com"))
    assert stored is not None
    assert stored.password_hash.startswith("$argon2id$")
    assert stored.password_hash != "password123"
    assert verify_password("password123", stored.password_hash)

    claims = jwt.decode(
        user_data["token"], settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
    )
    assert claims["sub"] == str(stored.id)


def test_register_rejects_duplicates(client) -> None:
    first = client.post("/api/users", json=registration_payload())
    assert first.status_code == 201

    same_email = client.post(
        "/api/users", json=registration_payload(username="grace", email="ADA@example.com")
    )
    assert same_email.status_code == 409
    assert same_email.json()["detail"] == "Email already registered"

    same_username = client.post(
        "/api/users", json=registration_payload(username="ada", email="grace@example.com")
    )
    assert same_username.status_code == 409
    assert same_username.json()["detail"] == "Username already taken"


@pytest.mark.parametrize(
    ("field", "value"),
    [("username", "ab"), ("email", "not-an-email"), ("password", "short")],
)
def test_register_validates_input(client, field: str, value: str) -> None:
    payload = registration_payload()
    payload["user"][field] = value
    response = client.post("/api/users", json=payload)
    assert response.status_code == 422
