"""
Unit tests for AuthService.
Uses an in-memory fake repository — no database, no HTTP, no Docker required.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

import pytest

from app.core.security import hash_password, verify_password, decode_token
from app.domain.interfaces.user_repository import AbstractUserRepository
from app.models.user import User
from app.services.auth_service import AuthError, AuthService


# ---------------------------------------------------------------------------
# Fake repository (in-memory, deterministic)
# ---------------------------------------------------------------------------

class FakeUserRepository(AbstractUserRepository):
    def __init__(self) -> None:
        self._store: dict[uuid.UUID, User] = {}

    def _make_user(
        self,
        *,
        email: str,
        full_name: str,
        hashed_password: str,
    ) -> User:
        user = User(
            id=uuid.uuid4(),
            email=email.lower().strip(),
            full_name=full_name,
            hashed_password=hashed_password,
            is_active=True,
            is_verified=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        self._store[user.id] = user
        return user

    async def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        return self._store.get(user_id)

    async def get_by_email(self, email: str) -> Optional[User]:
        email = email.lower().strip()
        return next((u for u in self._store.values() if u.email == email), None)

    async def create(self, *, email: str, full_name: str, hashed_password: str) -> User:
        return self._make_user(
            email=email, full_name=full_name, hashed_password=hashed_password
        )

    async def exists_by_email(self, email: str) -> bool:
        return await self.get_by_email(email) is not None


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.fixture
def repo() -> FakeUserRepository:
    return FakeUserRepository()


@pytest.fixture
def svc(repo: FakeUserRepository) -> AuthService:
    return AuthService(repo)


# --- register ---------------------------------------------------------------

@pytest.mark.asyncio
async def test_register_returns_tokens(svc: AuthService) -> None:
    tokens = await svc.register(email="alice@example.com", password="secret123", full_name="Alice")
    assert tokens.access_token
    assert tokens.refresh_token
    assert tokens.token_type == "bearer"


@pytest.mark.asyncio
async def test_register_hashes_password(svc: AuthService, repo: FakeUserRepository) -> None:
    await svc.register(email="bob@example.com", password="hunter2!", full_name="Bob")
    user = await repo.get_by_email("bob@example.com")
    assert user is not None
    assert verify_password("hunter2!", user.hashed_password)


@pytest.mark.asyncio
async def test_register_duplicate_email_raises(svc: AuthService) -> None:
    await svc.register(email="dup@example.com", password="pass1234", full_name="Dup")
    with pytest.raises(AuthError, match="already exists"):
        await svc.register(email="dup@example.com", password="other456", full_name="Dup2")


# --- login ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_login_valid_credentials(svc: AuthService) -> None:
    await svc.register(email="carol@example.com", password="correct!", full_name="Carol")
    tokens = await svc.login(email="carol@example.com", password="correct!")
    assert tokens.access_token


@pytest.mark.asyncio
async def test_login_wrong_password_raises(svc: AuthService) -> None:
    await svc.register(email="dave@example.com", password="rightpass", full_name="Dave")
    with pytest.raises(AuthError, match="Invalid"):
        await svc.login(email="dave@example.com", password="wrongpass")


@pytest.mark.asyncio
async def test_login_unknown_email_raises(svc: AuthService) -> None:
    with pytest.raises(AuthError, match="Invalid"):
        await svc.login(email="ghost@example.com", password="whatever")


@pytest.mark.asyncio
async def test_login_inactive_user_raises(svc: AuthService, repo: FakeUserRepository) -> None:
    await svc.register(email="eve@example.com", password="pass1234", full_name="Eve")
    user = await repo.get_by_email("eve@example.com")
    assert user is not None
    user.is_active = False
    with pytest.raises(AuthError, match="disabled"):
        await svc.login(email="eve@example.com", password="pass1234")


# --- refresh ----------------------------------------------------------------

@pytest.mark.asyncio
async def test_refresh_issues_new_access_token(svc: AuthService) -> None:
    tokens = await svc.register(email="frank@example.com", password="pass1234", full_name="Frank")
    new_tokens = await svc.refresh(refresh_token=tokens.refresh_token)
    assert new_tokens.access_token
    # The new access token should decode to the same user
    user_id_original = decode_token(tokens.access_token, "access")
    user_id_new = decode_token(new_tokens.access_token, "access")
    assert user_id_original == user_id_new


@pytest.mark.asyncio
async def test_refresh_with_access_token_raises(svc: AuthService) -> None:
    tokens = await svc.register(email="grace@example.com", password="pass1234", full_name="Grace")
    with pytest.raises(AuthError):
        await svc.refresh(refresh_token=tokens.access_token)  # wrong token type


@pytest.mark.asyncio
async def test_refresh_with_garbage_token_raises(svc: AuthService) -> None:
    with pytest.raises(AuthError):
        await svc.refresh(refresh_token="not.a.jwt")
