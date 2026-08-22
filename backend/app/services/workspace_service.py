"""
WorkspaceService — create and list workspaces for an authenticated user.
Depends on AbstractWorkspaceRepository (interface).
No SQLAlchemy, no FastAPI — pure business logic.
"""

from __future__ import annotations

import re
import uuid

from app.domain.interfaces.workspace_repository import AbstractWorkspaceRepository
from app.models.workspace import Workspace


class WorkspaceError(Exception):
    pass


def _slugify(text: str) -> str:
    """Convert workspace name to a URL-safe slug."""
    slug = text.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_-]+", "-", slug)
    slug = slug.strip("-")
    return slug[:90]  # keep within column length


class WorkspaceService:
    def __init__(self, workspace_repo: AbstractWorkspaceRepository) -> None:
        self._workspaces = workspace_repo

    async def create_workspace(
        self,
        *,
        name: str,
        owner_id: uuid.UUID,
    ) -> Workspace:
        base_slug = _slugify(name)
        if not base_slug:
            raise WorkspaceError("Workspace name produced an empty slug.")

        slug = base_slug
        counter = 1
        while await self._workspaces.slug_exists(slug):
            slug = f"{base_slug}-{counter}"
            counter += 1

        return await self._workspaces.create(name=name, slug=slug, owner_id=owner_id)

    async def list_workspaces(self, *, user_id: uuid.UUID) -> list[Workspace]:
        return await self._workspaces.list_for_user(user_id)

    async def get_workspace(
        self,
        *,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Workspace:
        """Returns the workspace only if the requesting user is a member."""
        workspace = await self._workspaces.get_by_id(workspace_id)
        if workspace is None:
            raise WorkspaceError("Workspace not found.")
        # Verify membership — list_for_user already does a JOIN, so check inclusion
        user_workspaces = await self._workspaces.list_for_user(user_id)
        if workspace_id not in {w.id for w in user_workspaces}:
            raise WorkspaceError("Access denied.")
        return workspace
