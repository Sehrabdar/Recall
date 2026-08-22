"""
AuthService — orchestrates user registration, login, and token refresh.
Depends on AbstractUserRepository (interface) and core security utils.
No SQLAlchemy, no FastAPI, no HTTP — pure business logic.
"""

from __future__ import annotations

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.domain.interfaces.user_repository import AbstractUserRepository
from app.models.user import User
from app.schemas.auth import TokenResponse


class AuthError(Exception):
    """Raised for all auth-related failures (wrong password, duplicate email, etc.)"""


class AuthService:
    def __init__(self, user_repo: AbstractUserRepository) -> None:
        self._users = user_repo

    async def register(
        self,
        *,
        email: str,
        password: str,
        full_name: str,
    ) -> TokenResponse:
        if await self._users.exists_by_email(email):
            raise AuthError("An account with this email already exists.")

        hashed = hash_password(password)
        user = await self._users.create(
            email=email,
            full_name=full_name,
            hashed_password=hashed,
        )
        return self._issue_tokens(user)

    async def login(self, *, email: str, password: str) -> TokenResponse:
        user = await self._users.get_by_email(email)
        if user is None or not verify_password(password, user.hashed_password):
            # Deliberately vague — don't leak whether the email exists
            raise AuthError("Invalid email or password.")
        if not user.is_active:
            raise AuthError("Account is disabled.")
        return self._issue_tokens(user)

    async def refresh(self, *, refresh_token: str) -> TokenResponse:
        try:
            user_id = decode_token(refresh_token, expected_type="refresh")
        except ValueError as exc:
            raise AuthError(str(exc)) from exc

        user = await self._users.get_by_id(__import__("uuid").UUID(user_id))
        if user is None or not user.is_active:
            raise AuthError("User not found or inactive.")
        return self._issue_tokens(user)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _issue_tokens(user: User) -> TokenResponse:
        user_id = str(user.id)
        return TokenResponse(
            access_token=create_access_token(user_id),
            refresh_token=create_refresh_token(user_id),
        )
