from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.exceptions.custom_exceptions import ForbiddenException, UnauthorizedException
from app.models.user import User, UserRole
from app.security.jwt import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedException("Authentication credentials were not provided")

    token_payload = decode_access_token(credentials.credentials)
    user_id = token_payload.get("sub")
    if not user_id:
        raise UnauthorizedException("Token missing subject")

    user = db.get(User, int(user_id))
    if not user:
        raise UnauthorizedException("User not found")
    return user


def require_owner(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.owner:
        raise ForbiddenException("Owner role required")
    return current_user


def require_customer(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.customer:
        raise ForbiddenException("Customer role required")
    return current_user
