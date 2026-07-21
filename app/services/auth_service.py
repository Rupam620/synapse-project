from sqlalchemy import select
from sqlalchemy.orm import Session

from app.exceptions.custom_exceptions import ConflictException, UnauthorizedException
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.security.jwt import create_access_token
from app.security.password import hash_password, verify_password


class AuthService:
    @staticmethod
    def register(db: Session, payload: RegisterRequest) -> User:
        existing = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
        if existing:
            raise ConflictException("Email already registered")

        user = User(
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            role=payload.role,
        )
        db.add(user)
        db.flush()
        db.refresh(user)
        return user

    @staticmethod
    def login(db: Session, payload: LoginRequest) -> str:
        user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
        if not user or not verify_password(payload.password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")
        return create_access_token(user_id=user.id, role=user.role.value)
