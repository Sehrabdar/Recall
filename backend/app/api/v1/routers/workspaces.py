"""
Workspaces router — thin layer: auth check, call WorkspaceService, return response.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace import CreateWorkspaceRequest, WorkspaceResponse
from app.services.workspace_service import WorkspaceError, WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _workspace_service(session: AsyncSession) -> WorkspaceService:
    return WorkspaceService(WorkspaceRepository(session))


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[WorkspaceResponse]:
    svc = _workspace_service(session)
    workspaces = await svc.list_workspaces(user_id=current_user.id)
    return [WorkspaceResponse.model_validate(w) for w in workspaces]


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    body: CreateWorkspaceRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> WorkspaceResponse:
    svc = _workspace_service(session)
    try:
        workspace = await svc.create_workspace(name=body.name, owner_id=current_user.id)
    except WorkspaceError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return WorkspaceResponse.model_validate(workspace)


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace(
    workspace_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> WorkspaceResponse:
    svc = _workspace_service(session)
    try:
        workspace = await svc.get_workspace(workspace_id=workspace_id, user_id=current_user.id)
    except WorkspaceError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return WorkspaceResponse.model_validate(workspace)
