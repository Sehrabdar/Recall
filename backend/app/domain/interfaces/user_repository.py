"""
Abstract repository interface for User persistence.
Domain layer — zero framework imports (only stdlib abc).
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod

from app.models.user import User


class AbstractUserRepository(ABC):
    @abstractmethod
    async def get_by_id(self, user_id: uuid.UUID) -> User | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def create(self, *, email: str, full_name: str, hashed_password: str) -> User: ...

    @abstractmethod
    async def exists_by_email(self, email: str) -> bool: ...
