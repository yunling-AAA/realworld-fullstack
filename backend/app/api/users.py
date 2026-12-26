from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import User
from app.schemas import AuthResponse, AuthUser, RegisterRequest
from app.security import create_access_token, hash_password

router = APIRouter(prefix="/api/users", tags=["users"])


@router.post("", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    data = payload.user

    existing = db.scalar(
        select(User).where(or_(User.email == data.email, User.username == data.username))
    )
    if existing is not None:
        detail = "Email already registered" if existing.email == data.email else "Username already taken"
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)

    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email or username already registered") from exc

    db.refresh(user)
    token = create_access_token(user.id)
    auth_user = AuthUser(
        email=user.email,
        token=token,
        username=user.username,
        bio=user.bio,
        image=user.image,
    )
    return AuthResponse(user=auth_user)
