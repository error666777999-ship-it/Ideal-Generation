from datetime import datetime
from zoneinfo import ZoneInfo
from app.core.security import (
    hash_password,
    verify_password,
    create_token,
    hash_token,
)
from app.core.logging_config import logger
from app.repositories import auth_repository
from app.repositories.auth_repository import refresh_session

class AuthError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def register_user(username: str, password: str):
    username = username.strip()

    if not username or not password.strip():
        raise AuthError(422, "Username and password are required")

    password_hash = hash_password(password)

    user, error = auth_repository.create_user(
        username,
        password_hash,
    )

    if error == "role_not_found":
        raise AuthError(404, "Role not found")

    if error == "username_exists":
        raise AuthError(409, "Username already exists")

    return user


def login_user(username: str, password: str):
    user = auth_repository.get_user_by_username(username.strip())

    if user is None or not verify_password(
        password,
        user["password_hash"],
    ):
        raise AuthError(401, "Invalid username or password")

    access_token = create_token()
    refresh_token = create_token()

    auth_repository.create_session(
        user["id"],
        hash_token(access_token),
        hash_token(refresh_token),
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "refresh_token": refresh_token,
    }


def get_current_user(token: str):
    token_hash = hash_token(token)

    user = auth_repository.get_user_by_access_token(token_hash)

    if user is None:
        raise AuthError(401, "Invalid or expired token")

    return user


def logout_user(token: str):
    token_hash = hash_token(token)

    session = auth_repository.delete_session(token_hash)

    if session is None:
        raise AuthError(401, "Invalid or expired token")

    started_at = session["started_at"]

    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=ZoneInfo("UTC"))

    started_at = started_at.astimezone(
        ZoneInfo("Asia/Almaty")
    )

    logger.info(
        "session ended for username=%s started_at=%s",
        session["username"],
        started_at.strftime("%Y-%m-%d %H:%M:%S"),
    )

    return {"message": "Logged out"}


def update_profile(user_id: int, bio: str):
    user = auth_repository.update_user_bio(
        user_id,
        bio.strip(),
    )

    if user is None:
        raise AuthError(404, "User not found")

    return user

def refresh_user_tokens(refresh_token: str):
    old_refresh_hash = hash_token(refresh_token)
    new_acces_token = create_token()
    new_refresh_token = create_token()
    
    session = refresh_session(
        old_refresh_hash,
        hash_token(new_acces_token),
        hash_token(new_refresh_token),
    )
    
    if session is None:
        raise AuthError(401,"Invalid or expired refresh token")
    return{
        "access_token": new_acces_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }
    
def get_sessions(user):
    sessions = auth_repository.get_user_sessions(user["id"])
    return{
        "sessions":sessions,
        "total":len(sessions),
    }

def delete_user_session(session_id:int,user):
    session = auth_repository.delete_user_session(
        user["id"],session_id,
    )
    if session is None:
        raise AuthError(404,"Session not found")
    return{
        "message": "Session terminated successfully",
        "session_id": session["id"],
    }