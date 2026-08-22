"""
Concrete SQLAlchemy implementation of AbstractWorkspaceRepository.
Only place in the codebase that executes SQLAlchemy queries for workspaces.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.interfaces.workspace_repository import AbstractWorkspaceRepository
from app.models.workspace import Workspace, WorkspaceMember, WorkspaceRole


class WorkspaceRepository(AbstractWorkspaceRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, workspace_id: uuid.UUID) -> Workspace | None:
        result = await self._session.execute(
            select(Workspace).where(Workspace.id == workspace_id)
        )
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Workspace | None:
        result = await self._session.execute(
            select(Workspace).where(Workspace.slug == slug.lower().strip())
        )
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: uuid.UUID) -> list[Workspace]:
        result = await self._session.execute(
            select(Workspace)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(WorkspaceMember.user_id == user_id)
            .order_by(Workspace.created_at)
        )
        return list(result.scalars().all())

    async def create(self, *, name: str, slug: str, owner_id: uuid.UUID) -> Workspace:
        workspace = Workspace(name=name.strip(), slug=slug.lower().strip())
        self._session.add(workspace)
        await self._session.flush()

        member = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=owner_id,
            role=WorkspaceRole.owner,
        )
        self._session.add(member)
        await self._session.flush()
        await self._session.refresh(workspace)
        return workspace

    async def slug_exists(self, slug: str) -> bool:
        result = await self._session.execute(
            select(Workspace.id).where(Workspace.slug == slug.lower().strip())
        )
        return result.scalar_one_or_none() is not None
