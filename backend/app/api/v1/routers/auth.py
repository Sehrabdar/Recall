"""
Auth router — thin layer: validate input, call AuthService, return response.
No business logic lives here.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthError, AuthService
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/auth", tags=["auth"])


def _auth_service(session: AsyncSession) -> AuthService:
    return AuthService(UserRepository(session))


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    svc = _auth_service(session)
    try:
        tokens = await svc.register(
            email=body.email,
            password=body.password,
            full_name=body.full_name,
        )
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    # Auto-create a default workspace for new users
    user = await UserRepository(session).get_by_email(body.email)
    if user:
        ws_svc = WorkspaceService(WorkspaceRepository(session))
        await ws_svc.create_workspace(
            name=f"{body.full_name}'s Workspace",
            owner_id=user.id,
        )

    await session.commit()
    return tokens


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    svc = _auth_service(session)
    try:
        return await svc.login(email=body.email, password=body.password)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    body: RefreshRequest,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    svc = _auth_service(session)
    try:
        return await svc.refresh(refresh_token=body.refresh_token)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)
