from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.schemas.auth import UserRegister, UserLogin, ProfileUpdate,RefreshRequest
from app.services import auth_service
from app.services.auth_service import AuthError,refresh_user_tokens
from app.core.dependencies import get_current_user




router = APIRouter()

bearer_scheme = HTTPBearer(auto_error=False)


def handle_auth_error(error: AuthError):
    raise HTTPException(
        status_code=error.status_code,
        detail=error.detail,
    )


@router.post("/register", status_code=201)
def register_user(data: UserRegister):
    try:
        return auth_service.register_user(
            data.username,
            data.password,
        )
    except AuthError as error:
        handle_auth_error(error)


@router.post("/login")
def login_user(data: UserLogin):
    try:
        return auth_service.login_user(
            data.username,
            data.password,
        )
    except AuthError as error:
        handle_auth_error(error)


@router.post("/logout")
def logout_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Bearer token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return auth_service.logout_user(credentials.credentials)
    except AuthError as error:
        handle_auth_error(error)


@router.patch("/me")
def update_me(
    data: ProfileUpdate,
    current_user: dict = Depends(get_current_user),
):
    try:
        return auth_service.update_profile(
            current_user["id"],
            data.bio,
        )
    except AuthError as error:
        handle_auth_error(error)

@router.post("/refresh")
def refresh_tokens(data:RefreshRequest):
    try:
        return refresh_user_tokens(data.refresh_token)
    except AuthError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=error.detail,
        )
        
@router.get("/sessions")
def get_sessions(
    current_user: dict = Depends(get_current_user),
):
    try:
        return auth_service.get_sessions(current_user)
    except AuthError as error:
        handle_auth_error(error)


@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    current_user: dict = Depends(get_current_user)
):
    try:
        return auth_service.delete_user_session(
            session_id,
            current_user
        )
    except AuthError as error:
        handle_auth_error(error)