from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.api.users import build_auth_response
from app.models import User
from app.schemas import AuthResponse

router = APIRouter(prefix="/api/user", tags=["users"])


@router.get("", response_model=AuthResponse)
def read_current_user(current_user: User = Depends(get_current_user)) -> AuthResponse:
    return build_auth_response(current_user)
