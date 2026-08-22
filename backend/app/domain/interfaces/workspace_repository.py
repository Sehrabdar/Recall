"""
Abstract repository interface for Workspace persistence.
Domain layer — zero framework imports.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod

from app.models.workspace import Workspace


class AbstractWorkspaceRepository(ABC):
    @abstractmethod
    async def get_by_id(self, workspace_id: uuid.UUID) -> Workspace | None: ...

    @abstractmethod
    async def get_by_slug(self, slug: str) -> Workspace | None: ...

    @abstractmethod
    async def list_for_user(self, user_id: uuid.UUID) -> list[Workspace]: ...

    @abstractmethod
    async def create(self, *, name: str, slug: str, owner_id: uuid.UUID) -> Workspace: ...

    @abstractmethod
    async def slug_exists(self, slug: str) -> bool: ...
